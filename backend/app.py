from flask import Flask, request, jsonify, render_template, send_from_directory
from ortools.sat.python import cp_model
from time import time
import os
import json

app = Flask(__name__, template_folder='templates', static_folder='static')

# Import bottleneck predictor (pure Python, no API dependencies)
try:
    from bottleneck_predictor import predict_bottlenecks_from_json
    BOTTLENECK_PREDICTION_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Warning: Bottleneck prediction not available: {e}")
    BOTTLENECK_PREDICTION_AVAILABLE = False


@app.route('/')
def index():
    """Main web interface"""
    return render_template('index.html')


def create_operation_data(operations):
    """
    ## Convert Data From Request to Usable Formats.
    ## Version 2.2.0
    ## Modified Date: 2024-07010
    ## Description: Consider priority

    Inputs:
        operations : List of operations in the format:
            {
                "operation": int,
                "smv": float,
                "operator": int,
                "efficiency": int,
                "availableTime": int,
                "operationSequence": int,
                "isDefaultSkill": int
                "priority": int
            }

    Outputs:
        A tuple containing:
            op_dic : Dictionary of operation-wise employee data in the format:
                { 
                    operation_id: [[employee_id, available_time, smv, isDefaultSkill, efficiency, smv_related_to_employee, priority ]],
                    ...
                }

            emp_dic : Dictionary of employee-wise operation data in the format:
                { 
                    employee_id: [[operation_id, available_time, smv_related_to_employee, priority ]],
                    ...
                }

            operation_data: Dictionary of maximum efficiency of an operation in the format:
                { operation_id: maximum_efficiency }

            employee_data : Dictionary of balance time for each employee in the format:
                { employee_id : balance_time}

            operation_sequence : Array to store operation sequence 
                [( sequence number, operation id ),]
    """
    op_dic = {}
    emp_dic = {}
    operation_data = {}
    employee_data = {}
    operation_sequence = []
    for operation in operations:
        op_id = operation["operation"]
        emp_id = operation["operator"]
        smv = operation["smv"]
        efficiency = operation["efficiency"]
        available_time = operation["availableTime"]
        isDefaultSkill = operation["isDefaultSkill"]
        operationSequence = operation["operationSequence"]
        priority = operation["priority"]
        available_minutes = operation["availableMinutes"]

        if op_id not in op_dic:
            op_dic[op_id] = [[emp_id, available_time, smv,
                              isDefaultSkill, efficiency, smv*100/efficiency, priority]]
        else:
            op_dic[op_id].append(
                [emp_id, available_time, smv, isDefaultSkill, efficiency, smv*100/efficiency, priority])

        if emp_id not in emp_dic:
            emp_dic[emp_id] = [[op_id, available_time, smv*100/efficiency, priority, available_minutes]]
        else:
            emp_dic[emp_id].append([op_id, available_time, smv*100/efficiency, priority, available_minutes])

        if op_id not in operation_data:
            operation_data[op_id] = efficiency
            operation_sequence.append((operationSequence, op_id))
        else:
            if efficiency > operation_data[op_id]:
                operation_data[op_id] = efficiency

        if emp_id not in employee_data:
            employee_data[emp_id] = available_time

    operation_sequence.sort()
    return op_dic, emp_dic, operation_data, employee_data, operation_sequence



def get_min_workability(op_dic):
    """

    ## Calculate the workability of operations and find min workability. 

    ### workability calculate for each operation by,

       loop though each employee who done the operation
       calculate workability

          >>  workability = available_time / employee vise SMV

       and add them


    Inputs:
        op_dic : Dictionary of operation-wise employee data in the format:
            { 
                operation_id: [[employee_id, available_time, smv, isDefaultSkill, efficiency, smv_related_to_employee ]],
                ...
            }

    Outputs:
        A tuple containing:

            min_workability : minimum workability of the operations

            operation_workability : Dictionary of workability for each operation in the format:
                { operation_id: workability }

    """
    min_workability = float("inf")
    operation_workability = {}
    for i in op_dic:
        workability = 0
        for j in op_dic[i]:
            workability += j[1]/j[5]
        operation_workability[i] = workability

    if min_workability > workability and workability != 0:
        min_workability = workability

    return int(min_workability), operation_workability




@app.route("/allocation", methods=['POST'])
def rebalancing():
    """
      # RE-BALANCING ALGORITHM
      # Version 2.2.0
      # Modified Date: 2024-07-01
      # Description: Consider priority in balancing logic
      #
      # Version 2.4.0
      # Modified Date: 2025-03-17
      # Description: Getting availableMinutes as a parameter (in operations) and passing in the response

    """
    data = request.get_json()
    if data is None:
        return jsonify({'message': 'No JSON data provided'}), 401
    
    return _rebalancing_logic(data)


def _rebalancing_logic(data):
    """
    Internal rebalancing logic - same function used by both /allocation and /balance
    """
    start_time = time()

    #   Validate Input Data
    check_list = [
        "lineLayout",
        "line",
        "defaultSkillRate",
        "hourlyTargetAt100",
        "minPiecesPerAllocation",
        "maxOperationsPerPerson",
        "operations"
    ]

    for i in check_list:
        if i not in data:
            return jsonify({'message': i + " Missing!"}), 401

    # Take data from the input
    lineLayout = data["lineLayout"]
    line = data["line"]
    defaultSkillRate = data["defaultSkillRate"]
    hourlyTargetAt100 = data["hourlyTargetAt100"]
    minPiecesPerAllocation = data["minPiecesPerAllocation"]
    maxOperationsPerPerson = data["maxOperationsPerPerson"]
    operations = data["operations"]

    try:
        # convert data into Data dictionaries
        op_dic, emp_dic, operation_data, employee_data, operation_sequence = create_operation_data(
            operations)

        # Find workability
        var_upper_bound, operation_workability = get_min_workability(op_dic)
    except Exception as e:
        print(e)
        return jsonify({'message': "Invalid Input Data"}), 401

    # Define the model
    model = cp_model.CpModel()

    # Create Variable for each operation and employee pairs
    con = []  # Store boolean variables
    all_cons = []  # store all variables
    for i in emp_dic.keys():

        for j in op_dic.keys():
            string = "x_e"+str(i)+"_o"+str(j)   # create variable name
            globals()[string] = model.NewIntVar(0, var_upper_bound, string)

            con.append(model.NewBoolVar(
                "con_{}".format("e" + str(i)+"_o"+str(j))))
            all_cons.append(globals()[string])

    # bound variable between mini pieces per allocation
    # Allow variables to be zero
    for i in range(len(all_cons)):
        model.Add(all_cons[i] == 0).OnlyEnforceIf(con[i].Not())
        model.Add(all_cons[i] >= minPiecesPerAllocation).OnlyEnforceIf(con[i])

    # Define maximum number of pieces that can create
    # Task is to maximize this number
    tot = model.NewIntVar(0, var_upper_bound, 'tot')

    # Create constrain that sum of all number of pieces related to same operation
    # must be equal to maximized total
    for i in op_dic:
        con = []
        for j in op_dic[i]:
            variable = "x_e"+str(j[0])+"_o"+str(i)
            con.append(globals()[variable])

        model.Add(sum(con) == tot)

    # Create constraint that sum of total time a employee can work is
    # equal or lesser than available time
    for j in emp_dic:
        con = []
        eff = []
        priorities = []
        for i in emp_dic[j]:
            key = "x_e"+str(j)+"_o"+str(i[0]) #x_e1_o1
            eff.append(int(round(i[2], 3)*1000))# [2500,....]
            con.append(globals()[key])# [x_e1_o1 > x_e1_o2,.....]
            priorities.append(i[3])#[1,2......]
        products = [variable * coefficient for variable, coefficient in zip(con, eff)]
        available_time = emp_dic[j][0][1]*1000
        model.Add(sum(products) <= available_time)

        # Block the user from allocating more than maximum operation per person
        if len(con) > maxOperationsPerPerson:
            grain_used = [model.NewBoolVar(
                'grain{}_used'.format(i)) for i in range(len(con))]
            for grain in range(len(con)):
                model.Add(con[grain] > 0).OnlyEnforceIf(grain_used[grain])
                model.Add(con[grain] == 0).OnlyEnforceIf(
                    grain_used[grain].Not())

            model.Add(sum(grain_used) <= maxOperationsPerPerson)

        
        # Priority Constraint
        for p in range(len(priorities)):
            for q in range(p + 1, len(priorities)):
                if priorities[p] < priorities[q]:
                    model.Add(con[p] > con[q])
                    

    # Maximize the total
    model.Maximize(tot)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 180
    solver.parameters.random_seed = 0  # Fixed seed for deterministic results
    status = solver.Solve(model)

    # Generate the response
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:

        balancedNoOfPieces = solver.ObjectiveValue()
        isBalanced = 1
        if balancedNoOfPieces == 0:
            isBalanced = 0
            balancedNoOfPieces = 0
        processTime = time() - start_time
        defaultSkillRate = defaultSkillRate
        lineEfficiency = round(
            balancedNoOfPieces*100/hourlyTargetAt100) if hourlyTargetAt100 != 0 else 0
        response_operations = []
        matchedOperationCount = 0
        operationCount = 0

        for sequence in operation_sequence:

            op_id = sequence[1]
            seq_number = sequence[0]
            for operation in op_dic[op_id]:
                key = "x_e"+str(operation[0])+"_o"+str(op_id)
                pieces = solver.Value(globals()[key])

                if pieces == 0:
                    continue
                isDefaultSkill = operation[3]
                if pieces > 0:
                    operationCount += 1

                    if isDefaultSkill != 1:
                        matchedOperationCount += 1

                response_operation = {}
                e_id = operation[0]
                workability = int(employee_data[e_id]/operation[5])
                balance_time = employee_data[e_id] - pieces*operation[5]
                employee_data[e_id] = balance_time

                # Retrieve availableMinutes
                available_minutes = None
                for emp_entry in emp_dic.get(e_id, []):
                    if emp_entry[0] == op_id:
                        available_minutes = emp_entry[4]
                        break
                if available_minutes is None:
                    available_minutes = 0  # Default if not found

                response_operation["operation"] = op_id
                response_operation["smv"] = operation[2]
                response_operation["operator"] = e_id
                response_operation["efficiency"] = operation[4]
                response_operation["availableTime"] = operation[1]
                response_operation["operationSequence"] = seq_number
                response_operation["isDefaultSkill"] = isDefaultSkill
                response_operation["workTime"] = round(
                    pieces * operation[5], 2)
                response_operation["noOfPieces"] = pieces
                response_operation["balanceTime"] = round(
                    balance_time, 3) if balance_time > 0 else 0
                response_operation["workability"] = workability
                response_operation["operationWorkability"] = int(
                    operation_workability[op_id])
                response_operation["operationMaxEfficiency"] = operation_data[op_id]
                response_operation["minWorkability"] = var_upper_bound
                response_operation["canAllocate"] = 1
                response_operation["allocationOrder"] = 1
                response_operation["availableMinutes"] = available_minutes

                response_operations.append(response_operation)

        matchPercentage = round(
            matchedOperationCount*100/operationCount) if operationCount != 0 else 0
        to_send = {}
        to_send["lineLayout"] = lineLayout
        to_send["line"] = line
        to_send["isBalanced"] = isBalanced
        to_send["processTime"] = processTime
        to_send["balancedNoOfPieces"] = balancedNoOfPieces
        to_send["defaultSkillRate"] = defaultSkillRate
        to_send["hourlyTargetAt100"] = hourlyTargetAt100
        to_send["matchPercentage"] = matchPercentage
        to_send["lineEfficiency"] = lineEfficiency
        to_send["operations"] = response_operations
        return jsonify(to_send)

    else:
        isBalanced = 0
        processTime = time() - start_time
        balancedNoOfPieces = 0
        matchPercentage = 0
        lineEfficiency = 0
        response_operations = []

        # return jsonify({'message': "No Solution Found!"}), 401
        to_send = {}
        to_send["lineLayout"] = lineLayout
        to_send["line"] = line
        to_send["isBalanced"] = isBalanced
        to_send["processTime"] = processTime
        to_send["balancedNoOfPieces"] = balancedNoOfPieces
        to_send["defaultSkillRate"] = defaultSkillRate
        to_send["hourlyTargetAt100"] = hourlyTargetAt100
        to_send["matchPercentage"] = matchPercentage
        to_send["lineEfficiency"] = lineEfficiency
        to_send["operations"] = response_operations
        return jsonify(to_send)


@app.route('/balance', methods=['POST'])
def balance():
    """Web endpoint - accepts file upload and uses same rebalancing function"""
    # Handle file upload
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Validate file extension
        if not file.filename.lower().endswith('.json'):
            return jsonify({
                'error': f'Invalid file type. Please upload a JSON file (.json). Got: {file.filename}'
            }), 400
        
        # Read and parse JSON
        file_content = file.read().decode('utf-8')
        
        # Quick validation - check if it looks like JSON (starts with { or [)
        file_content_stripped = file_content.strip()
        if not (file_content_stripped.startswith('{') or file_content_stripped.startswith('[')):
            return jsonify({
                'error': 'Invalid JSON file. File should contain valid JSON starting with { or [. '
                        'Please check that you selected a JSON file, not a Python or other text file.'
            }), 400
        
        try:
            data = json.loads(file_content)
        except json.JSONDecodeError as e:
            return jsonify({
                'error': f'Invalid JSON format: {str(e)}. Please ensure the file contains valid JSON.'
            }), 400
    except Exception as e:
        return jsonify({'error': f'File processing error: {str(e)}'}), 400
    
    # Use the same rebalancing logic with parsed data
    try:
        return _rebalancing_logic(data)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Error in rebalancing: {str(e)}'}), 500


@app.route('/predict_bottlenecks', methods=['POST'])
def predict_bottlenecks_web():
    """Web endpoint for bottleneck prediction"""
    try:
        if not BOTTLENECK_PREDICTION_AVAILABLE:
            return jsonify({'error': 'Bottleneck prediction not available'}), 500
        
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Predict bottlenecks
        result = predict_bottlenecks_from_json(data)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    # Create templates and static directories if they don't exist
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    # Run in debug mode for development
    app.run(debug=True, host="0.0.0.0", port=6010)
    # For production, use:
    # from waitress import serve
    # serve(app, host="0.0.0.0", port=6010)

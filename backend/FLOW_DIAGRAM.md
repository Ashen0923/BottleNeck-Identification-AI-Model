# Application Flow Diagram

## 🎯 Complete User Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER STARTS                              │
│                    Opens http://localhost:6010                   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    WEB INTERFACE LOADS                           │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  File Upload Section                                    │    │
│  │  [Choose JSON File] Button                              │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │  [Balance Line] Button (Disabled)                      │    │
│  │  [Show Bottleneck] Button (Disabled)                   │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
        ┌────────────────────┴────────────────────┐
        │                                         │
        ▼                                         ▼
┌──────────────────┐                    ┌──────────────────┐
│ User selects     │                    │ JavaScript       │
│ JSON file        │                    │ validates JSON   │
└────────┬─────────┘                    └────────┬─────────┘
         │                                        │
         └────────────┬──────────────────────────┘
                      │
                      ▼
         ┌────────────────────────┐
         │ Enable "Balance" Button│
         └────────────┬───────────┘
                      │
                      ▼
         ┌────────────────────────┐
         │ User clicks            │
         │ "Balance Line"         │
         └────────────┬───────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (JavaScript)                         │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ 1. Create FormData with JSON file                      │    │
│  │ 2. Show loading spinner                                │    │
│  │ 3. Send POST request to /balance                       │    │
│  │    fetch('/balance', { method: 'POST', body: formData })│   │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND (/balance route)                      │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ 1. Receive file upload                                 │    │
│  │ 2. Read file content                                   │    │
│  │ 3. Parse JSON                                          │    │
│  │ 4. Call perform_balancing(data)                        │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              perform_balancing() Function                        │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 1: Validate Input Data                           │    │
│  │   ✓ lineLayout, line, defaultSkillRate, etc.          │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 2: Create Data Structures                        │    │
│  │   • op_dic: Operations → Employees mapping            │    │
│  │   • emp_dic: Employees → Operations mapping           │    │
│  │   • operation_data: Max efficiency per operation      │    │
│  │   • employee_data: Available time per employee        │    │
│  │   • operation_sequence: Ordered operations            │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 3: Calculate Workability                         │    │
│  │   • For each operation, calculate total capacity      │    │
│  │   • Find minimum workability (bottleneck capacity)    │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 4: Build Constraint Programming Model            │    │
│  │   • Create OR-Tools CpModel                           │    │
│  │   • Define variables (pieces per employee-operation)  │    │
│  │   • Add constraints:                                  │    │
│  │     - Min pieces per allocation                       │    │
│  │     - Max operations per person                       │    │
│  │     - Available time limits                           │    │
│  │     - Priority constraints                            │    │
│  │     - All operations must sum to same total           │    │
│  │   • Maximize total pieces                             │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 5: Solve Optimization Problem                    │    │
│  │   • Use CP-SAT solver                                 │    │
│  │   • Find optimal allocation                           │    │
│  │   • Timeout: 180 seconds                              │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 6: Generate Response                             │    │
│  │   • Extract solution values                           │    │
│  │   • Calculate metrics:                                │    │
│  │     - balancedNoOfPieces                              │    │
│  │     - lineEfficiency                                  │    │
│  │     - matchPercentage                                 │    │
│  │   • Build operations response                         │    │
│  │   • Return result dictionary                          │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND Returns JSON                          │
│  {                                                               │
│    "isBalanced": 1,                                             │
│    "balancedNoOfPieces": 56,                                    │
│    "lineEfficiency": 95.5,                                      │
│    "operations": [...]                                          │
│  }                                                               │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (JavaScript)                         │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ 1. Receive JSON response                               │    │
│  │ 2. Hide loading spinner                                │    │
│  │ 3. Display summary metrics                             │    │
│  │ 4. Populate results table                              │    │
│  │ 5. Enable "Show Bottleneck" button                     │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    USER SEES RESULTS                             │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Summary Dashboard:                                     │    │
│  │   • Balanced Pieces: 56                                │    │
│  │   • Line Efficiency: 95.5%                             │    │
│  │   • Match Percentage: 80%                              │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Results Table:                                         │    │
│  │   Operation | Operator | Pieces | Work Time | ...     │    │
│  │   ─────────────────────────────────────────────────    │    │
│  │   82438     | 12387    | 28     | 45.5     | ...     │    │
│  │   ...                                                   │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
         ┌────────────────────────┐
         │ User clicks            │
         │ "Show Bottleneck"      │
         └────────────┬───────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (JavaScript)                         │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ 1. Get balancedResult (stored from previous step)      │    │
│  │ 2. Show loading spinner                                │    │
│  │ 3. Send POST to /predict_bottlenecks                   │    │
│  │    fetch('/predict_bottlenecks', {                     │    │
│  │      method: 'POST',                                   │    │
│  │      body: JSON.stringify(balancedResult)              │    │
│  │    })                                                  │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│          BACKEND (/predict_bottlenecks route)                   │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ 1. Receive JSON data                                   │    │
│  │ 2. Call predict_bottlenecks_from_json(data)           │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│         bottleneck_predictor.py Module                           │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 1: Extract Features                              │    │
│  │   • Convert operations to DataFrame                   │    │
│  │   • Calculate operation-level stats                   │    │
│  │   • Calculate operator-level stats                    │    │
│  │   • Calculate allocation-level stats                  │    │
│  │   • Create relative features                          │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 2: Load ML Model                                 │    │
│  │   • Load bottleneck_model.pkl                         │    │
│  │   • Load feature_names.pkl                            │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 3: Make Predictions                              │    │
│  │   • Prepare features in correct order                 │    │
│  │   • Run model.predict() for each operation            │    │
│  │   • Get bottleneck probabilities                      │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Step 4: Add Bottleneck Info                           │    │
│  │   • Add isBottleneckOperation (0 or 1)                │    │
│  │   • Add bottleneckProbability (0.0 to 1.0)            │    │
│  │   • Add operationTime                                 │    │
│  │   • Add top-level: hasBottleneck,                     │    │
│  │     bottleneckOperations, bottleneckOperationCount    │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND Returns Enhanced JSON                 │
│  {                                                               │
│    ... (all previous fields) ...,                              │
│    "hasBottleneck": 1,                                         │
│    "bottleneckOperations": [82438, 82440],                     │
│    "operations": [                                             │
│      {                                                          │
│        ... (all previous fields) ...,                          │
│        "isBottleneckOperation": 1,                             │
│        "bottleneckProbability": 0.85,                          │
│        "operationTime": 45.5                                   │
│      }                                                          │
│    ]                                                            │
│  }                                                               │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (JavaScript)                         │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ 1. Receive enhanced JSON                               │    │
│  │ 2. Hide loading spinner                                │    │
│  │ 3. Update table with bottleneck badges                 │    │
│  │ 4. Display bottleneck analysis section                 │    │
│  │ 5. Show detailed bottleneck information                │    │
│  └────────────────────────────────────────────────────────┘    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    USER SEES BOTTLENECK RESULTS                  │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Results Table (Updated):                               │    │
│  │   Operation | Operator | ... | Bottleneck              │    │
│  │   ─────────────────────────────────────────────────    │    │
│  │   82438     | 12387    | ... | [Yes] Badge            │    │
│  │   82439     | 12394    | ... | [No] Badge             │    │
│  └────────────────────────────────────────────────────────┘    │
│  ┌────────────────────────────────────────────────────────┐    │
│  │ Bottleneck Analysis Section:                           │    │
│  │   ⚠️ Has Bottleneck: Yes                               │    │
│  │   Bottleneck Operations: 82438, 82440                  │    │
│  │                                                        │    │
│  │   • Operation 82438 - Operator 12387                  │    │
│  │     Probability: 85% | Operation Time: 45.5           │    │
│  │   • Operation 82440 - Operator 12391                  │    │
│  │     Probability: 72% | Operation Time: 38.2           │    │
│  └────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

## 🔄 Key Decision Points

### Decision Point 1: File Selection
- **Action**: User selects JSON file
- **Validation**: JavaScript validates JSON structure
- **Outcome**: Enable "Balance Line" button

### Decision Point 2: After Balancing
- **Action**: Balance process completes
- **Check**: Is balanced? Has operations?
- **Outcome**: Enable "Show Bottleneck" button

### Decision Point 3: Bottleneck Analysis
- **Action**: User clicks "Show Bottleneck"
- **Check**: Has balanced result?
- **Outcome**: Display bottleneck analysis

## 📊 Data Transformation Points

1. **Input JSON** → **Data Structures** (op_dic, emp_dic)
2. **Data Structures** → **Constraint Model** (OR-Tools)
3. **Constraint Model** → **Solution** (Optimal allocation)
4. **Solution** → **Output JSON** (Balanced allocation)
5. **Output JSON** → **Features DataFrame** (ML features)
6. **Features DataFrame** → **Predictions** (Bottleneck flags)
7. **Predictions** → **Enhanced JSON** (Final result)

## ⚡ Performance Considerations

- **Balancing**: Max 180 seconds timeout
- **Bottleneck Prediction**: Usually < 1 second
- **File Upload**: Depends on file size
- **Frontend Updates**: Asynchronous (non-blocking)




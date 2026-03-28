# Line Balancing & Bottleneck Identification Web App

Web application for line balancing and bottleneck identification from allocation JSON files.

## Structure

- `bottleneck_predictor.py` - Main module for bottleneck prediction (pure Python)
- `test_bottleneck_predictor.py` - Test script showing how to use the module
- `app.py` - Flask web application with balancing and bottleneck prediction
- `templates/index.html` - Web interface for file upload and results display

## Web App Usage

### Running the Web Application

1. Start the Flask server:
```bash
cd backend
python app.py
```

2. Open your browser and navigate to:
```
http://localhost:6010
```

3. **Upload JSON File**: Click "Choose JSON File" and select your allocation JSON file with the following structure:
```json
{
    "lineLayout": 2974,
    "line": 439,
    "defaultSkillRate": 50,
    "hourlyTargetAt100": 20,
    "minPiecesPerAllocation": 1,
    "maxOperationsPerPerson": 4,
    "standardSmv": 20.31,
    "operations": [
        {
            "operation": 82438,
            "smv": 1,
            "operator": 12387,
            "employeeStatus": 1,
            "efficiency": 200,
            "availableTime": 60,
            "availableMinutes": 60,
            "operationSequence": 2,
            "isDefaultSkill": 0,
            "priority": 0
        }
        // ... more operations
    ]
}
```

4. **Balance Line**: Click the "Balance Line" button to process the allocation and see results in a table.

5. **Show Bottleneck**: After balancing, click "Show Bottleneck" to identify bottleneck operations and operators.

### Features

- **File Upload**: Import JSON allocation files
- **Line Balancing**: Optimize operation allocation using constraint programming
- **Results Table**: View detailed allocation results with all metrics
- **Bottleneck Analysis**: Identify bottleneck operations with probability scores
- **Summary Dashboard**: See key metrics at a glance

## Programmatic Usage

### Method 1: Using Convenience Function

```python
from bottleneck_predictor import predict_bottlenecks_from_json
import json

# Load your balanced allocation JSON
with open('balanced_allocation.json', 'r') as f:
    json_data = json.load(f)

# Predict bottlenecks
result = predict_bottlenecks_from_json(json_data)

# Result now has bottleneck information added
print(f"Has bottleneck: {result['hasBottleneck']}")
print(f"Bottleneck operations: {result['bottleneckOperations']}")
```

### Method 2: Using Class Directly

```python
from bottleneck_predictor import BottleneckPredictor
import json

# Create predictor instance
predictor = BottleneckPredictor()

# Load your JSON
with open('balanced_allocation.json', 'r') as f:
    json_data = json.load(f)

# Predict bottlenecks
result = predictor.predict_bottlenecks(json_data)
```

## Output Format

The function returns the same JSON with added fields:

**Each operation gets:**
- `isBottleneckOperation`: 1 if bottleneck, 0 if not
- `bottleneckProbability`: Model confidence (0.0 to 1.0)
- `operationTime`: MAX workTime for this operation

**Top level gets:**
- `hasBottleneck`: 1 if any bottleneck exists, 0 otherwise
- `bottleneckOperations`: List of bottleneck operation IDs
- `bottleneckOperationCount`: Number of bottleneck operations

## Testing

Run the test script:
```bash
cd backend
python test_bottleneck_predictor.py
```

## Model Files Required

Make sure these files exist in `../models/` directory:
- `bottleneck_model.pkl` - Trained model
- `feature_names.pkl` - Feature names list

## Dependencies

Install required packages:
```bash
pip install -r requirements.txt
```

Required packages include:
- Flask (for web interface)
- ortools (for constraint programming)
- pandas, numpy, scikit-learn, joblib (for bottleneck prediction)
- waitress (for production server)


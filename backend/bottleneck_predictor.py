"""
Bottleneck Prediction Module
Pure Python module for predicting bottlenecks from balanced allocation JSON
"""
import pandas as pd
import numpy as np
import joblib
import os


class BottleneckPredictor:
    """Class to predict bottlenecks from balanced allocation JSON"""
    
    def __init__(self, model_dir=None):
        """
        Initialize the predictor by loading the model and feature names
        
        Args:
            model_dir: Directory containing the saved model files (default: ../models from backend/)
        """
        if model_dir is None:
            # Default to ../models relative to backend folder
            backend_dir = os.path.dirname(os.path.abspath(__file__))
            self.model_dir = os.path.join(os.path.dirname(backend_dir), 'models')
        else:
            self.model_dir = model_dir
        self.model = None
        self.feature_names = None
        self.load_model()
    
    def load_model(self):
        """Load the saved model and feature names"""
        try:
            model_path = os.path.join(self.model_dir, 'bottleneck_model.pkl')
            feature_names_path = os.path.join(self.model_dir, 'feature_names.pkl')
            
            if not os.path.exists(model_path):
                raise FileNotFoundError(f"Model file not found: {model_path}")
            if not os.path.exists(feature_names_path):
                raise FileNotFoundError(f"Feature names file not found: {feature_names_path}")
            
            self.model = joblib.load(model_path)
            self.feature_names = joblib.load(feature_names_path)
            
            print(f"✅ Model loaded successfully from {model_path}")
            print(f"✅ Feature names loaded: {len(self.feature_names)} features")
            
        except Exception as e:
            print(f"⚠️  Error loading model: {e}")
            raise
    
    def extract_features_from_json(self, json_data):
        """
        Extract and calculate features from JSON output (balanced allocation result)
        
        Args:
            json_data: Dictionary containing the balanced allocation JSON
            
        Returns:
            DataFrame with one row per operation, containing all features needed for model
        """
        operations = json_data.get('operations', [])
        
        if not operations:
            return pd.DataFrame()
        
        # Convert operations to DataFrame
        df = pd.DataFrame(operations)
        
        # Map JSON field names to feature names (matching training)
        df['workTime'] = df['workTime']
        df['smv_feature'] = df['smv']
        df['noOfPieces'] = df['noOfPieces']
        df['operationSequence'] = df['operationSequence']
        df['efficiency'] = df['efficiency']
        df['operation'] = df['operation']
        df['operator'] = df['operator']
        df['spareTime'] = df.get('balanceTime', 0)  # balanceTime maps to spareTime
        
        # Extract allocation-level info
        allocation_id = 0  # Not in JSON, but needed for grouping - use 0 as placeholder
        df['allocation_id'] = allocation_id
        
        # Map top-level fields
        df['hourly_target'] = json_data.get('hourlyTargetAt100', 0)
        df['default_skill_rate'] = json_data.get('defaultSkillRate', 50)
        df['layout_id'] = json_data.get('lineLayout', 0)
        df['line_id'] = json_data.get('line', 0)
        
        # Calculate operational_smv from standardSmv if available, or from operations
        if 'standardSmv' in json_data and json_data.get('standardSmv', 0) > 0:
            operational_smv = json_data['standardSmv']
        else:
            # Calculate as sum of unique operation SMVs (each operation counted once)
            operational_smv = df.groupby('operation')['smv'].first().sum() if len(df) > 0 else 0
        df['operational_smv'] = operational_smv
        
        # Calculate operation-level aggregated features
        operation_stats = df.groupby('operation').agg({
            'workTime': ['max', 'mean', 'min', 'std', 'count'],
            'noOfPieces': 'sum',
            'efficiency': 'mean'
        }).reset_index()
        
        operation_stats.columns = ['operation', 'op_max_work_time', 'op_mean_work_time', 
                                   'op_min_work_time', 'op_std_work_time', 'op_num_operators', 
                                   'op_total_pieces', 'op_avg_efficiency']
        
        df = df.merge(operation_stats, on='operation', how='left')
        
        # Calculate operation_time (MAX workTime per operation)
        df['operation_time'] = df.groupby('operation')['workTime'].transform('max')
        
        # Calculate operator-level aggregated features
        operator_stats = df.groupby('operator').agg({
            'workTime': ['sum', 'mean', 'max', 'count'],
            'noOfPieces': 'sum',
            'efficiency': 'mean'
        }).reset_index()
        
        operator_stats.columns = ['operator', 'operator_total_work_time', 'operator_mean_work_time',
                                  'operator_max_work_time', 'operator_num_operations',
                                  'operator_total_pieces', 'operator_avg_efficiency']
        
        df = df.merge(operator_stats, on='operator', how='left')
        
        # Calculate operator_total_load (SUM workTime per operator)
        df['operator_total_load'] = df.groupby('operator')['workTime'].transform('sum')
        
        # Calculate allocation-level features
        num_operations = df['operation'].nunique()
        num_operators = df['operator'].nunique()
        alloc_mean_work_time = df['workTime'].mean()
        alloc_std_work_time = df['workTime'].std()
        alloc_max_work_time = df['workTime'].max()
        alloc_max_operation_time = df['operation_time'].max()
        
        # Add allocation-level features to all rows
        df['num_operations'] = num_operations
        df['num_operators'] = num_operators
        df['alloc_mean_work_time'] = alloc_mean_work_time
        df['alloc_std_work_time'] = alloc_std_work_time if not pd.isna(alloc_std_work_time) else 0
        df['alloc_max_work_time'] = alloc_max_work_time
        df['alloc_max_operation_time'] = alloc_max_operation_time
        
        # Calculate relative features
        df['workTime_ratio'] = df['workTime'] / df['alloc_max_work_time'].replace(0, 1)
        df['operationTime_ratio'] = df['operation_time'] / df['alloc_max_operation_time'].replace(0, 1)
        
        # Calculate operatorLoad_ratio
        max_operator_load = df['operator_total_load'].max()
        df['operatorLoad_ratio'] = df['operator_total_load'] / max_operator_load if max_operator_load > 0 else 0
        
        # Handle missing values
        df = df.fillna(0)
        
        # Replace inf values with 0
        df = df.replace([np.inf, -np.inf], 0)
        
        return df
    
    def get_feature_columns(self, features_df):
        """
        Extract features in the exact order required by the model
        
        Args:
            features_df: DataFrame with all features
            
        Returns:
            DataFrame with features in correct order, with missing features filled with 0
        """
        feature_df = pd.DataFrame()
        
        for feature in self.feature_names:
            if feature in features_df.columns:
                feature_df[feature] = features_df[feature]
            else:
                # Add missing feature with zeros
                feature_df[feature] = 0
        
        # Fill any remaining NaN values
        feature_df = feature_df.fillna(0)
        
        return feature_df
    
    def predict_bottlenecks(self, json_data):
        """
        Predict bottlenecks from balanced allocation JSON
        
        Args:
            json_data: Dictionary containing balanced allocation JSON
            
        Returns:
            Dictionary with predictions added to each operation:
            - Each operation gets: isBottleneckOperation, bottleneckProbability, operationTime
            - Top level gets: hasBottleneck, bottleneckOperations, bottleneckOperationCount
        """
        if self.model is None or self.feature_names is None:
            raise ValueError("Model not loaded. Call load_model() first.")
        
        # Extract features
        features_df = self.extract_features_from_json(json_data)
        
        if features_df.empty:
            raise ValueError("Failed to extract features from JSON")
        
        # Get features in correct order
        X = self.get_feature_columns(features_df)
        
        # Make predictions
        predictions = self.model.predict(X)
        probabilities = self.model.predict_proba(X)[:, 1]  # Probability of class 1 (bottleneck)
        
        # Create a copy of JSON data to modify
        result_json = json_data.copy()
        operations = result_json.get('operations', [])
        
        # Create a mapping from operation and operator to prediction
        operation_operator_map = {}
        for idx, row in features_df.iterrows():
            op_id = int(row['operation'])
            operator_id = int(row['operator'])
            key = (op_id, operator_id)
            operation_operator_map[key] = {
                'prediction': int(predictions[idx]),
                'probability': float(probabilities[idx]),
                'operation_time': float(row['operation_time'])
            }
        
        # Add bottleneck info to each operation
        bottleneck_operations = []
        has_bottleneck = 0
        
        for operation in operations:
            op_id = operation.get('operation')
            operator_id = operation.get('operator')
            key = (op_id, operator_id)
            
            if key in operation_operator_map:
                pred_info = operation_operator_map[key]
                
                # Add bottleneck fields to operation
                operation['isBottleneckOperation'] = pred_info['prediction']
                operation['bottleneckProbability'] = round(pred_info['probability'], 4)
                operation['operationTime'] = round(pred_info['operation_time'], 2)
                
                # Track bottleneck operations
                if pred_info['prediction'] == 1:
                    has_bottleneck = 1
                    if op_id not in bottleneck_operations:
                        bottleneck_operations.append(op_id)
            else:
                # If key not found, set default values
                operation['isBottleneckOperation'] = 0
                operation['bottleneckProbability'] = 0.0
                operation['operationTime'] = operation.get('workTime', 0.0)
        
        # Add top-level bottleneck information
        result_json['hasBottleneck'] = has_bottleneck
        result_json['bottleneckOperations'] = sorted(bottleneck_operations)
        result_json['bottleneckOperationCount'] = len(bottleneck_operations)
        
        return result_json


def predict_bottlenecks_from_json(json_data, model_dir=None):
    """
    Convenience function to predict bottlenecks from JSON
    
    Args:
        json_data: Dictionary containing balanced allocation JSON
        model_dir: Directory containing model files (default: ../models)
        
    Returns:
        Dictionary with bottleneck predictions added
    """
    predictor = BottleneckPredictor(model_dir=model_dir)
    return predictor.predict_bottlenecks(json_data)


# Example usage:
if __name__ == '__main__':
    # Example JSON input
    example_json = {
        "balancedNoOfPieces": 56.0,
        "defaultSkillRate": 50,
        "hourlyTargetAt100": 188,
        "line": 643,
        "lineLayout": 3367,
        "operations": [
            {
                "operation": 89043,
                "workTime": 9.46,
                "smv": 0.25,
                "operator": 16714,
                "efficiency": 73.992,
                "operationSequence": 1,
                "noOfPieces": 28,
                "balanceTime": 50.54
            }
            # ... more operations
        ]
    }
    
    # Predict bottlenecks
    try:
        result = predict_bottlenecks_from_json(example_json)
        print("Predictions added successfully!")
        print(f"Has bottleneck: {result.get('hasBottleneck')}")
        print(f"Bottleneck operations: {result.get('bottleneckOperations')}")
    except Exception as e:
        print(f"Error: {e}")


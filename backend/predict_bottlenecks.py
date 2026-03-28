"""
Simple script to predict bottlenecks from JSON file
Usage: python predict_bottlenecks.py input.json output.json
"""
import json
import sys
from bottleneck_predictor import predict_bottlenecks_from_json


def main():
    if len(sys.argv) < 2:
        print("Usage: python predict_bottlenecks.py <input_json_file> [output_json_file]")
        print("Example: python predict_bottlenecks.py balanced_allocation.json output.json")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'output_with_bottlenecks.json'
    
    try:
        # Load input JSON
        print(f"Loading JSON from: {input_file}")
        with open(input_file, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        print(f"✅ JSON loaded successfully!")
        print(f"   Number of operations: {len(json_data.get('operations', []))}")
        
        # Predict bottlenecks
        print("\nPredicting bottlenecks...")
        result = predict_bottlenecks_from_json(json_data)
        
        # Save output
        print(f"\nSaving result to: {output_file}")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        # Display summary
        print("\n" + "="*80)
        print("PREDICTION RESULTS")
        print("="*80)
        print(f"Has bottleneck: {result.get('hasBottleneck')}")
        print(f"Bottleneck operations: {result.get('bottleneckOperations')}")
        print(f"Bottleneck operation count: {result.get('bottleneckOperationCount')}")
        
        print(f"\nOperation details:")
        for i, op in enumerate(result.get('operations', []), 1):
            is_bottleneck = op.get('isBottleneckOperation', 0)
            prob = op.get('bottleneckProbability', 0.0)
            status = "⚠️  BOTTLENECK" if is_bottleneck else "✅ OK"
            print(f"  {i}. Operation {op['operation']} (Operator {op['operator']}): {status}")
            if is_bottleneck:
                print(f"     Probability: {prob:.2%}")
                print(f"     Operation Time: {op.get('operationTime', 0):.2f}")
        
        print(f"\n✅ Result saved to: {output_file}")
        
    except FileNotFoundError:
        print(f"❌ Error: File not found: {input_file}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON file: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()




#!/bin/bash

# Validation Loop for DisWeT
# Runs pytest and run_analysis.py 10 times to ensure stability.

echo "Starting 10x Validation Loop..."

for i in {1..10}
do
    echo "=== ITERATION $i ==="
    
    # 1. Run Tests
    echo "  Running tests..."
    python3 -m pytest > /dev/null 2>&1
    TEST_EXIT=$?
    
    if [ $TEST_EXIT -ne 0 ]; then
        echo "  [FAILED] Tests failed on iteration $i"
        exit 1
    fi
    echo "  [PASS] Tests passed."
    
    # 2. Run Analysis
    echo "  Running analysis..."
    python3 run_analysis.py > /dev/null 2>&1
    RUN_EXIT=$?
    
    if [ $RUN_EXIT -ne 0 ]; then
        echo "  [FAILED] Analysis failed on iteration $i"
        exit 1
    fi
    echo "  [PASS] Analysis passed."
    
    # 3. Check Outputs
    if [ ! -f "results_analysis/qc/QC_Report_Weather.pdf" ]; then
        echo "  [FAILED] QC Report not found!"
        exit 1
    fi
    
    if [ ! -f "results_analysis/monthly_energy_timeseries.png" ]; then
        echo "  [FAILED] Monthly Energy Distribution plot not found!"
        exit 1
    fi
    
    echo "  [PASS] Outputs verified."
    
done

echo ""
echo "=== SUCCESS: 10/10 Iterations Passed ==="
echo "All systems robust and stable."

# Acceptance Test Checklist: GUI (US06)

## Setup
1. Open a terminal in the project root.
2. Run the command: `python -m py_pip_man gui`
3. Verify that the window opens correctly and the title is "pypipman".

## Step 1: Project Selection
1. Click the **"Analyze Project"** button.
2. Navigate to `tests/acceptance/fixtures/` and select the `FakeProject` folder.
3. Verify that the label below the buttons updates to: `Selected project: FakeProject`.
4. Verify that the **"Analyze"** button is now enabled.

## Step 2: Execution and Dashboard Loading
1. Click the **"Analyze"** button.
2. Wait for the processing to finish.
3. Verify that the header label updates to: `Project analyzed: FakeProject`.

## Step 3: Metrics Verification (Cards)
Check if the top metric cards display the exact expected values for the `FakeProject`:
- [ ] **Total:** 9
- [ ] **Declared:** 5
- [ ] **Ghost:** 1
- [ ] **Zombie:** 0
- [ ] **Missing:** 0
- [ ] **Unused:** 3

## Step 4: Filters and Table Interaction
1. Click the **"Ghost (1)"** filter button.
   - [ ] Verify that only `boto3` appears in the table.
2. Click the **"Unused (3)"** filter button.
   - [ ] Verify that `flask`, `numpy`, and `pandas` appear in the table.
3. Click the **"Outdated"** filter button.
   - [ ] Verify that the table updates to show packages with their comparison versions.

## Step 5: Visual Charts
1. Click the **"Charts"** filter button.
2. Verify that the table disappears and is replaced by a horizontal bar chart.
3. Verify that the chart bars accurately reflect the values from the metric cards.
4. Click the **"All"** filter to return to the table view.

## Notes
* **Partial US Fulfillment:** The user story requests metrics for dependency "size" and "age". The current application backend and UI do not support or display these attributes.
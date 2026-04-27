# Acceptance Test Checklist: TUI

## Setup
1. Open a terminal in the project root.
2. Run the command: `python -m py_pip_man menu`
3. Verify that the terminal clears and the "MAIN MENU" panel appears.

## Step 1: Navigation Mechanics
1. Press the **Down Arrow** key twice.
   - [ ] Verify the selection indicator (`>`) moves down to "Settings".
2. Press the **Up Arrow** key once.
   - [ ] Verify the selection indicator moves up to "Import file".
3. Press **Escape**.
   - [ ] Verify the application exits gracefully, printing "Exiting...".

## Step 2: Settings Configuration
1. Run `python -m py_pip_man menu` again.
2. Navigate to **Settings** and press **Enter**.
3. Select **Default Output Format** and press **Enter**.
4. Type `json` and press **Enter**.
5. Press **Escape** to return to the MAIN MENU.

## Step 3: Project Analysis
1. Select **Import directory** and press **Enter**.
2. When prompted for the directory path, type the path to the fixture: `tests/acceptance/fixtures/FakeProject` and press **Enter**.
3. Wait for the "Analyzing project..." status to complete.
   - [ ] Verify that the "Analysis Result" panel appears.
   - [ ] Verify that the report displays sections for Declared, Ghost, and Zombie dependencies with the correct colors.
   - [ ] Verify the "Graph Summary" is printed below the dependencies.
4. Press **Enter** to return to the MAIN MENU.

## Step 4: File Analysis
1. Select **Import file** and press **Enter**.
2. Type the path to a specific file: `tests/acceptance/fixtures/FakeProject/src/main.py` and press **Enter**.
   - [ ] Verify that the "Analysis Result" panel appears, scoped only to the imports found in that specific file.
3. Press **Enter** to return to the MAIN MENU.

## Step 5: Exit
1. Select **Exit** and press **Enter**.
   - [ ] Verify the application closes.
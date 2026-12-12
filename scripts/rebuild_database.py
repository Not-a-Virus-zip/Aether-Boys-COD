import sys
import sqlite3
from pathlib import Path

# Test mode will fill the database with sample data upon rebuild.
TEST_MODE = False

# This code gets the home directory based on the current file path: "BASE_DIR/scripts/rebuild_database.py"
#        rebuild_database.py      scripts  base directory
#                 vvvv              vvv    vvv
BASE_DIR = Path(__file__).resolve().parent.parent
# This gets the path to the meal planner
DB_PATH = BASE_DIR / 'data' / 'mymealplanner.db'
SCRIPT_PATH = BASE_DIR / 'data'
TEST_PATH = SCRIPT_PATH / 'test_data'

FOUNDATION_FILES = (
    'MMP_Create_Tables.sql',
    'MMP_Insert_MeasureType.sql',
)

INGREDIENT_FILE = 'MMP_Insert_Ingredients.sql'

TEST_FILES = (
    'MMP_Insert_Test_Data.sql',
    'MMP_Insert_Event_Data.sql',
)

sys.path.insert(0, str(BASE_DIR))
from src.database.database_tools import get_connection

# Rebuilds and deletes all previous data in the database
def rebuild_database(): 
    with get_connection() as con:
        try:
            cur = con.cursor()
            for file in FOUNDATION_FILES:
                print(f'Reading {file}...')
                with open(SCRIPT_PATH/file) as sql_file:
                    script = sql_file.read()
                cur.executescript(script)
            if TEST_MODE:
                for file in TEST_FILES:
                    print(f'Reading {file}...')
                    with open(TEST_PATH/file) as sql_file:
                        script = sql_file.read()
                    cur.executescript(script)
            else:
                print(f'Reading {INGREDIENT_FILE}...')
                with open(SCRIPT_PATH/INGREDIENT_FILE) as sql_file:
                    script = sql_file.read()
                cur.executescript(script)
        except sqlite3.Error:
            con.rollback()
            raise
    print('Rollback finished!')

if __name__ == '__main__':
    response = ''
    while response != 'y' and response != 'n':
        if TEST_MODE:
            print('### WARNING: TEST MODE ON ###')
        response = input('Are you sure you want to rebuild? (All data will be deleted) [Y/n] ') or 'y'
        if response.lower().strip() == 'y':
            rebuild_database()
        elif response.lower().strip() == 'n':
            print('No changes made.')
        else:
            print('Please enter y or n')
    
            
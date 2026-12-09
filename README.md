# Meal Planner
MyMealPlanner is a local Python based desktop application designed to solve the everyday hassle of meal planning and grocery shopping. The software allows users to build a catalog of meals, schedule them on a calendar, and maintain a “virtual pantry” of owned ingredients.

## Installation Instructions
To set up the development environment, run the setup shell script for your environment.

* **Windows:** `setup_dev_env.bat` or `setup_dev_env.ps1`
* **Linux:** `setup_dev_env.sh`

To run the program, run `MealPlanner.py` using the virtual environment created by the shell script.

## Architecture
The Meal Planner is constructed from three components.

### The Frontend
The frontend contains all the code for constructing the application's user interface. The frontend code contains one primary file and several secondary files, including one for each tab of the interface and a few files containing shared functionality.
* Primary File
    * `user_interface_impl.py`
* Tab Implementations
    * `calendar.py`
    * `shopping_list_generator.py`
    * `virtual_pantry.py`
    * `ingredients_list.py`
    * `meal_catalog.py`
* Shared Functionality
    * `edit_menu.py`
    * `treeview_tools.py`

The EditMenu system, found in `edit_menu.py` is of particular note, since every tab features at least one pop-up interface constructed using it. An EditMenu allows for the easy construction of visually coherent pop-up menus with minimal amounts of boilerplate code.

### The Backend
The backend acts as a bridge between the database and the frontend. For each tab in the UI, the backend has a corresponding file implementing the behaviors of that tab's interface. Each file contains datatypes used to represent information stored in the database used by that part of the code.

Take note of the DataUpdate system, found in `src/update_flags.py`. Whenever the backend modifies the database, it sends an update to the frontend to refresh any user interface elements which reference the modified data.

### The Database
The database contains two files. `database_logic.py` contains the interface that the backend uses to talk to the database, and `database_tools.py` contains implementation details used by the interface.

## Technologies
The Meal Planner UI is implemented with Tkinter. Data is stored in an SQLite database according to the schemas found in `data/MMP_Create_Tables.sql`.
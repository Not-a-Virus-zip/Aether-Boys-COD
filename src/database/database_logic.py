# Purpose: Get data to and from the database.
import sqlite3 as sql

from .database_tools import SelectDB, get_connection
from ..errors import (
    QueryInvalidFK,
    DuplicateKeyError,
    QueryDeleteError,
)


type Name = str
type Tag = str

# This class covers all requests that the Ingredient screen will make
class IngredientQuery(SelectDB):

    # Variables needed for SELECT
    select_query = 'SELECT i.ingredientID, i.name, i.tag, i.measureID, mt.name ' \
                   'FROM Ingredient as i ' \
                   'LEFT JOIN MeasureType as mt ' \
                       'ON i.measureID = mt.measureID '
    accepted_filters = {'name': 'i.name', 'tag': 'i.tag', 'id': 'i.ingredientID', 'unit': 'mt.name'}
    accepted_sorts = {'name': 'i.name', 'tag': 'i.tag', 'date': 'i.ingredientID', 'unit': 'mt.name'}

    # Variables needed for DELETE
    delete_table_name = 'Ingredient'
    delete_id_name = 'ingredientID'

    # Stores new data in the database
    @staticmethod
    def run_insert(ingredient_name: str, tag: str | None, measure_id: int | str):
        valid_check = IngredientQuery.run_select(filter_column='unit', filter_value=str(measure_id))
        if valid_check is None:
            raise QueryInvalidFK('Measure Type', measure_id)
        with get_connection() as con:
            cur = con.cursor()
            cur.execute("INSERT INTO Ingredient(name, tag, measureID) VALUES (?, ?, ?)", 
                        (ingredient_name, tag, measure_id,))
        

    # Updates an existing entry
    @staticmethod
    def run_update(ingredient_id: int, ingredient_name: str, tag: str | None, measure_id: int | str):
        valid_check = IngredientQuery.run_select(filter_column='unit', filter_value=str(measure_id))
        if valid_check is None:
            raise QueryInvalidFK('Measure Type', measure_id)
        try: 
            with get_connection() as con:
                cur = con.cursor()
                cur.execute('UPDATE Ingredient ' \
                            'SET name = ?, tag = ?, measureID = ?' \
                            'WHERE ingredientID = ?;',
                            (ingredient_name, tag, measure_id, ingredient_id))
        except sql.IntegrityError as e:
            print(f'{e}: There was an invalid ID given. Please check!')


    # Runs a select query on all ingredient tags
    @staticmethod
    def run_get_tags(filter_value: str | None = None) -> list[tuple[str]]:
        query = ('SELECT DISTINCT tag '
                'FROM Ingredient '
                "WHERE tag IS NOT NULL AND TRIM(tag) <> '' ")
        filter_tuple = ()

        if filter_value is not None:
            query += 'AND tag LIKE ? '
            filter_tuple = (f'%{filter_value}%',)
        query += 'ORDER BY tag;'

        with get_connection() as con:
            return con.execute(query, filter_tuple).fetchall()


# This class covers all requests that the Virtual Pantry screen will make
class VirtualPantryQuery(SelectDB):

    # Variables needed for SELECT
    select_query = 'SELECT vp.ingredientID, i.name, vp.qtyHave, mt.measureID, mt.name, mt.Abbreviation ' \
                  'FROM VirtualPantry as vp ' \
                  'JOIN MeasureType as mt ' \
                      'ON vp.measureID = mt.measureID ' \
                  'JOIN Ingredient as i ' \
                      'ON vp.ingredientID = i.ingredientID '
    accepted_filters = {'ingredient': 'i.name', 'id': 'vp.ingredientID'}
    accepted_sorts = {'ingredient': 'i.name', 'date': 'vp.ingredientID'}

    delete_table_name = 'VirtualPantry'
    delete_id_name = 'ingredientID'

    # Stores new data in the database
    @staticmethod
    def run_insert(ingredient_id: int, qty_owned: float, measure_id: str):
        try:
            with get_connection() as con:
                cur = con.cursor()
                cur.execute("INSERT INTO VirtualPantry (ingredientID, qtyHave, measureID) VALUES (?, ?, ?)", 
                            (ingredient_id, qty_owned, measure_id,))
        except sql.IntegrityError as e:
            raise DuplicateKeyError from e


    # Updates an existing entry
    @staticmethod
    def run_update(ingredient_id: int, qty: str, measure_id: str):
        try:
            with get_connection() as con:
                cur = con.cursor()
                cur.execute('UPDATE VirtualPantry ' \
                            'SET qtyHave = ?, measureID = ? ' \
                            'WHERE ingredientID = ?;',
                            (qty, measure_id, ingredient_id))
                print(f"Adding {ingredient_id} {qty} {measure_id}")
        except sql.IntegrityError as e:
            print(f'{e}: There was an invalid ID given for measure {measure_id!r}. Please check!')

    @staticmethod
    def run_bulk_insert_update(changed_ing: tuple[tuple[int, float, int]]):
        try:
            with get_connection() as con:
                cur = con.cursor()
                cur.executemany(
                    """
                    INSERT INTO VirtualPantry(ingredientID, qtyHave, measureID) VALUES (?,?,?)
                    ON CONFLICT(ingredientID) DO UPDATE SET
                        qtyHave = excluded.qtyHave,
                        measureID = excluded.measureID
                    ;
                    """,
                changed_ing)
        except sql.IntegrityError as e:
            print(f'There was an error updating the VirtualPantry for the shopping trip.')

    @classmethod
    def run_bulk_delete(cls, vpantry_ids: list[int]):
        try:
            with get_connection() as con:
                cur = con.cursor()
                cur.executemany(f'DELETE FROM {cls.delete_table_name} WHERE {cls.delete_id_name} = ?', [(vpantry_id,) for vpantry_id in vpantry_ids])
        except sql.IntegrityError as e:
            raise QueryDeleteError from e

    # Grabs only info needed for backend. No user facing values
    @staticmethod
    def run_select_backend() -> list[tuple]:
        with get_connection() as con:
            cur = con.cursor()
            return cur.execute(
            """
            SELECT vp.ingredientID, vp.qtyHave, mt.name
            FROM VirtualPantry as vp
            JOIN MeasureType as mt
                ON vp.measureID = mt.measureID
            """).fetchall()



class MeasureTypeQuery(SelectDB):

    select_query = 'SELECT * ' \
                   'FROM MeasureType '
    accepted_filters = {'name': 'name','id': 'measureID', 'dimension': 'dimension'}
    accepted_sorts = {'name': 'name', 'id': 'measureID', 'dimension': 'dimension'}

    @staticmethod
    def get_dimension(name: str):
        with get_connection() as con:
            cur = con.cursor()
            row = cur.execute("""
                        WITH mes_tp AS (
                            SELECT mt.dimension
                            FROM MeasureType as mt
                            WHERE ? = mt.name
                        )
                        SELECT mt.name, mt.measureID
                        FROM MeasureType as mt 
                        WHERE dimension = (SELECT dimension FROM mes_tp)
                        """, (name,))
            return row.fetchall()

    @staticmethod
    def get_all_dimensions() -> list[str]:
        with get_connection() as con:
            cur = con.cursor()
            row = cur.execute("""
                SELECT DISTINCT mt.dimension
                FROM MeasureType as mt
                """)
            return [str(dim) for (dim,) in row.fetchall()]

class SimpleMealQuery(SelectDB):

    select_query = 'SELECT mealID, name, tag, description ' \
                   'FROM Meal '
    accepted_filters = {'name': 'name', 'id': 'mealId', 'tag': 'tag'}
    accepted_sorts = {'name': 'name', 'id': 'mealId', 'tag': 'tag'}


class DetailedMealQuery(SelectDB):

    select_query = 'SELECT m.mealID, m.name, m.tag, m.picture, m.description, m.recipe, ' \
                   'mi.ingredientID, i.name, i.tag, i.measureID, mti.name, ' \
                   'mi.qty, mi.measureID, mtm.name ' \
                   'FROM Meal as m '\
                   'LEFT JOIN MealIngredient as mi '\
                       'on mi.mealID = m.mealID '\
                   'LEFT JOIN Ingredient as i '\
                       'ON i.ingredientID = mi.ingredientID '\
                   'LEFT JOIN MeasureType as mtm '\
                       'ON mtm.measureID = mi.measureID '\
                   'LEFT JOIN MeasureType as mti '\
                       'ON mti.measureID = i.measureID '
    accepted_filters = {'name' : 'm.name', 'id': 'm.mealID', 'tag': 'm.tag'}
    accepted_sorts = {'name' : 'm.name', 'date': 'm.mealID', 'tag': 'm.tag'}

    delete_table_name = 'Meal'
    delete_id_name = 'mealID'

    @staticmethod
    def run_insert(name: str, 
                   tag: str | None = None, 
                   picture: str | None = None, 
                   description: str | None = None, 
                   recipe : str | None = None
                   ) -> int:
        with get_connection() as con:
            cur = con.cursor()
            cur.execute('INSERT INTO Meal(name, tag, picture, description, recipe) VALUES (?, ?, ?, ?, ?);', 
                        (name, tag, picture, description, recipe))
            meal_id = cur.lastrowid
            if meal_id is None:
                raise ValueError('Insert into Meal did not give a row ID')
            return meal_id
        
    @staticmethod
    def run_update(meal_id: int,
                   name: str,
                   tag: str | None = None, 
                   picture: str | None = None, 
                   description: str | None = None, 
                   recipe : str | None = None):
        with get_connection() as con:
            cur = con.cursor()
            cur.execute('UPDATE Meal SET name = ?, tag = ?, picture = ?, description = ?, recipe = ? WHERE mealID = ? ;',
                        (name, tag, picture, description, recipe, meal_id))


class MealIngredientsQuery():
    @staticmethod
    def run_update(meal_id: int,
                   ingredients: dict):
        """ingredients: {ing_id: (qty, measure_id)}"""
        with get_connection() as con:
            cur = con.cursor()
            rows = cur.execute('SELECT ingredientID FROM MealIngredient WHERE mealID = ?', (meal_id,)).fetchall()
            existing_ing = {r[0] for r in rows}  # This gives a set of unique ing_id

            removed = existing_ing - ingredients.keys()  # Gives us the difference of ids (thanks discrete math)

            # Removes missing ingredients (They were removed by user)
            if removed is not None:
                cur.executemany('DELETE FROM MealIngredient WHERE mealID = ? AND ingredientID = ?', [(meal_id, ing_id) for ing_id in removed],)

            # Inserts new and updates old
            cur.executemany(
                'INSERT INTO MealIngredient (mealID, ingredientID, qty, measureID) ' \
                'VALUES (?,?,?,?) ' \
                'ON CONFLICT (mealID, ingredientID) ' \
                'DO UPDATE SET qty = excluded.qty, measureID = excluded.measureID ',
                [(meal_id, ing_id, qty, measure_id) for ing_id, (qty, measure_id) in ingredients.items()]
            )

    @staticmethod
    def run_shared_ingredient(ingredient_id: int) -> int:
        """Gets the number of meals that have this ingredient"""
        with get_connection() as con:
            cur = con.cursor()
            row = cur.execute(
                """
                SELECT COUNT(mealID)
                FROM MealIngredient
                WHERE ingredientID = ?
                """,
                (ingredient_id,))
            return row.fetchone()[0]


class EventQuery(SelectDB):
    select_query = 'SELECT e.eventID, e.date, e.time, m.mealID, m.name ' \
                   'FROM Event AS e ' \
                   'JOIN Meal AS m ' \
                       'ON e.mealID = m.mealID '
    accepted_filters = {'meal' : 'm.mealID', 'id': 'e.eventID', 'date': 'e.date', 'time': 'e.time'}
    accepted_sorts = {'date/time': 'e.date, e.time', 'date': 'e.date', 'meal' : 'm.mealID', 'id': 'e.eventID', 'time': 'e.time'}

    delete_table_name = 'Event'
    delete_id_name = 'eventID'

    @staticmethod
    def run_insert(date: str,
                   time: str,
                   meal_id: int
                   ) -> None:
        with get_connection() as con:
            cur = con.cursor()
            cur.execute('INSERT INTO Event(date, time, mealID) VALUES (?,?,?)', (date, time, meal_id))


    @staticmethod
    def run_update(event_id: int,
                   date: str,
                   time: str,
                   meal_id: int
                   ) -> None:
        with get_connection() as con:
            cur = con.cursor()
            cur.execute('UPDATE Event '\
                        'SET date = ?, time = ?, mealID = ? '\
                        'WHERE eventID = ?', (date, time, meal_id, event_id))


class ShoppingListQuery():
    @staticmethod
    def run_select_owned_ingredients(start_date: str, end_date: str)-> list[tuple]:
        with get_connection() as con:
            cur = con.cursor()
            rows = cur.execute('SELECT vp.ingredientID, vp.qtyHave, vp.measureID, mt.name ' \
            'FROM VirtualPantry AS vp ' \
            'JOIN MeasureType AS mt ON mt.measureID = vp.measureID ' \
            'WHERE vp.ingredientID IN (' \
                'SELECT mi.ingredientID ' \
                'FROM Event AS e ' \
                'JOIN MealIngredient AS mi ON mi.mealID = e.mealID '\
                'WHERE e.date BETWEEN ? AND ?)', (start_date, end_date))
        return rows.fetchall()

    @staticmethod
    def run_select_needed_ingredients(start_date: str, end_date: str)-> list[tuple]:
        with get_connection() as con:
            cur = con.cursor()
            rows = cur.execute(
                """
                SELECT mi.ingredientID,
                       i.name,
                       mi.qty,
                       mi.measureID,
                       mt.name AS unit
                FROM Event AS e
                JOIN MealIngredient AS mi ON mi.mealID = e.mealID
                JOIN Ingredient AS i ON i.ingredientID = mi.ingredientID
                JOIN MeasureType AS mt ON mt.measureID = mi.measureID
                WHERE e.date BETWEEN ? AND ?
                """,
                (start_date, end_date)
            )
        return rows.fetchall()

    @staticmethod
    def run_meal_count(start_date: str, end_date: str) -> int:
        with get_connection() as con:
            cur = con.cursor()
            row = cur.execute(
                """
                SELECT COUNT(e.mealID)
                FROM Event AS e
                WHERE e.date BETWEEN ? AND ?
                """,
            (start_date, end_date)
            ).fetchone()

            return row[0]



# Deals with saved shopping lists for archival purposes
class DetailedShopHistoryQuery(SelectDB):
    select_query = """
                   SELECT ti.ingredientID, 
                       i.name,
                       i.tag,
                       ti.tripID, 
                       ti.qty, 
                       ti.measureID,
                       mt.name AS unit
                   FROM TripIngredient as ti
                   JOIN Ingredient as i ON i.ingredientID = ti.ingredientID
                   JOIN MeasureType as mt ON ti.measureID = mt.measureID
                   """
    accepted_filters = {'trip': 'ti.tripID', 'ingredient': 'i.ingredientID'}
    accepted_sorts = {'trip': 'ti.tripID', 'ingredient': 'i.ingredientID'}

    delete_table_name = 'SavedTrip'
    delete_id_name = 'tripID'

    @staticmethod
    def run_start_trip(current_date: str,
                   start_date: str,
                   end_date: str,
                   ) -> int:
        """Returns the trip ID associated with the new event"""
        with get_connection() as con:
            cur = con.cursor()
            cur.execute("""
                        INSERT INTO SavedTrip(dateShopped, startDate, endDate)
                        VALUES (?, ?, ?)
                        """, 
                        (current_date, start_date, end_date))
        trip_id = cur.lastrowid
        if trip_id is None:
            raise ValueError('Data not inserted properly, could not return a proper trip_id')
        return trip_id

    @staticmethod
    def run_update(trip_id: int, 
                   ingredients_bought: dict) -> None:
        """ingredients_bought = ingredient_id: (qty, measure_id)"""
        with get_connection() as con:
            cur = con.cursor()
            rows = cur.execute('SELECT ingredientID FROM TripIngredient WHERE tripID = ?', (trip_id,)).fetchall()
            existing_ing = {r[0] for r in rows}  # This gives a set of unique ing_id

            removed = existing_ing - ingredients_bought.keys()  # Gives us the difference of ids (thanks discrete math)

            # Removes missing ingredients (They were removed by user)
            if removed is not None:
                cur.executemany('DELETE FROM TripIngredient WHERE tripID = ? AND ingredientID = ?', [(trip_id, ing_id) for ing_id in removed],)

            # Inserts new and updates old
            cur.executemany(
                """
                INSERT INTO TripIngredient(ingredientID, tripID, qty, measureID) 
                VALUES (?, ?, ?, ?)
                ON CONFLICT(ingredientID, tripID)
                DO UPDATE SET qty = excluded.qty, measureID = excluded.measureID""",
                [(ing_id, trip_id, qty, measure_id) for ing_id, (qty, measure_id) in ingredients_bought.items()]
            )

    @staticmethod
    def run_mark_complete(trip_id: int) -> None:
        with get_connection() as con:
            cur = con.cursor()
            cur.execute("""
                        UPDATE SavedTrip
                        SET isCompleted = 1
                        WHERE tripID = ?
                        """, (trip_id,))

    @staticmethod
    def run_get_unfinished_trip():
        """Gets a trip if still incomplete"""
        with get_connection() as con:
            cur = con.cursor()
            row = cur.execute("""
                                SELECT * FROM SavedTrip
                                ORDER BY tripID DESC
                                LIMIT 1
                                """)
            data = row.fetchone()
            if data is not None and data[4] == 0:
                return data
            else:
                return None

class SimpleShopHistoryQuery(SelectDB):
    select_query = """
                   SELECT st.tripID, st.dateShopped, st.startDate, st.endDate, COUNT(ti.ingredientID)
                   FROM SavedTrip as st
                   LEFT JOIN TripIngredient as ti
                       WHERE st.tripID = ti.tripID
                   """
    accepted_filters = {'date': 'st.dateShopped'}
    accepted_sorts = {'date': 'st.dateShopped', 'range': 'st.startDate'}
    group_by_value = 'st.tripID'
    

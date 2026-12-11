from __future__ import annotations
from dataclasses import dataclass
from datetime import date, timedelta

import pint

from . import (
    ingredient_list as il,
    virtual_pantry as vp,
    units as u,
    backend_tools as bt,
)
from ..database.database_logic import (
    ShoppingListQuery as shop_query,
    DetailedShopHistoryQuery as dshop_history,
)
from ..user_interface import user_interface_impl as ui
from ..update_flags import DataUpdate
from ..database.database_tools import load_measure_ids

@dataclass(frozen=True)
class ShoppingList:
    # note: the "..." syntax is how you say that a tuple has any number of values of one specific type
    ingredients_needed: tuple[tuple[il.ExistingIngredient, pint.Quantity], ...]
    meal_count: int
    date_range: tuple[date, date]

@dataclass(frozen=True)
class CurrentShoppingTrip(ShoppingList):
    id: int

@dataclass(frozen=True)
class ShoppingTripResults:
    based_on: CurrentShoppingTrip
    ingredients_actually_purchased: tuple[tuple[il.ExistingIngredient, pint.Quantity], ...]

class ShoppingListGenerator:
    def __init__(self, app: ui.Application, virtual_pantry: vp.VirtualPantry) -> None:
        self.app = app
        self.virtual_pantry = virtual_pantry
        self.current_trip = None
        


    def get_current_shopping_trip(self) -> CurrentShoppingTrip | None:
        """If there is an active shopping trip, return it, otherwise return None"""
        old_trip = dshop_history.run_get_unfinished_trip()  # Checks if there is an unfinished trip
        if old_trip is not None:
            current_cart = self.get_needed_ingredients(date.fromisoformat(old_trip[2]), date.fromisoformat(old_trip[3]))
            self.current_trip = CurrentShoppingTrip(current_cart.ingredients_needed, current_cart.meal_count, current_cart.date_range, old_trip[0])
        return self.current_trip

    def cancel_shopping_trip(self, trip: CurrentShoppingTrip):
        """Cancel the given shopping trip. `trip` should be the current shopping trip"""
        dshop_history.run_delete(trip.id)  # Removes the trip from history, since canceled
        if self.current_trip is None or self.current_trip.id != trip.id:
            raise Exception("trip != current trip")
        self.current_trip = None

    def start_shopping_trip(self, shopping_list: ShoppingList) -> CurrentShoppingTrip:
        """Set `shopping_list` as the current shopping list. (raise error if one already exists)"""
        assert self.current_trip is None
        current_id = dshop_history.run_start_trip(date.today().isoformat(), shopping_list.date_range[0].isoformat(), shopping_list.date_range[1].isoformat())
        self.current_trip = CurrentShoppingTrip(shopping_list.ingredients_needed, shopping_list.meal_count, shopping_list.date_range, current_id)
        return self.current_trip

    def complete_shopping_trip(self, shopping_list: ShoppingTripResults):
        """Deposit the items purchased on a shopping trip into the virtual pantry and clear the current shopping list"""
        assert self.current_trip is not None
        measure_ids = load_measure_ids()

        # Adds to VP
        self.virtual_pantry.add_purchased_ingredients(shopping_list.ingredients_actually_purchased)

        # Adds to history
        new_ingredients = {ingredient[0].id: (ingredient[1].magnitude, bt.pint_to_measure_ids(measure_ids, ingredient[1])) 
                           for ingredient in shopping_list.ingredients_actually_purchased}
        dshop_history.run_update(self.current_trip.id, new_ingredients)
        # Marks trip as complete
        dshop_history.run_mark_complete(self.current_trip.id)

        # clear the current shopping trip
        self.current_trip = None

        # Notify the user interface that the virtual pantry has changed
        self.app.handle_update(DataUpdate.VirtualPantry)


    def get_needed_ingredients(self, start_date: date, end_date: date) -> ShoppingList:
        """Gets a list of ingredients in range of dates"""
        needed = (
            (il.ExistingIngredient(name, '', u.MeasureType(measure_id, measure_name), ing_id), qty, meal_id) 
            for meal_id, ing_id, name, qty, measure_id, measure_name
            in shop_query.run_select_needed_ingredients(start_date.isoformat(), end_date.isoformat())
        )
        id_to_ingredient: dict[int, il.ExistingIngredient] = {}
        id_to_qty: dict[int, pint.Quantity] = {}
        meals = set()
        for ingr, qty, meal_id in needed:
            meals.add(int(meal_id))
            id_to_ingredient[ingr.id] = ingr
            qty = qty * ingr.measurement_type.pint_unit
            if ingr.id in id_to_qty:
                id_to_qty[ingr.id] += qty
            else:
                id_to_qty[ingr.id] = qty

        # subtract virtual pantry ingredients from our shopping list
        for ingr, qty in self.virtual_pantry.load_virtual_pantry_contents():

            # do we need this ingredient
            required_qty = id_to_qty.get(ingr.id)
            if required_qty is not None:
                
                actual_required_qty = required_qty - qty
                if actual_required_qty.magnitude > 0:
                    id_to_qty[ingr.id] = actual_required_qty
                else:
                    del id_to_qty[ingr.id]

        final_ingredient_list = tuple(
            (id_to_ingredient[ing_id], qty)
            for ing_id, qty in id_to_qty.items()
        )
        return ShoppingList(final_ingredient_list, len(meals), (start_date, end_date))

    def get_meal_count(self, start_date: date, end_date: date) -> int:
        return shop_query.run_meal_count(start_date.isoformat(), end_date.isoformat())
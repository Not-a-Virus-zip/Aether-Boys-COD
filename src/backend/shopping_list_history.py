from __future__ import annotations
from dataclasses import dataclass
from datetime import date

import pint

from . import (
    ingredient_list as il,
    virtual_pantry as vp,
    units as u,
)
from ..database.database_logic import (
    ShoppingListQuery as shop_query,
    DetailedShopHistoryQuery as dhistory_query,
    SimpleShopHistoryQuery as shistory_query,
)
from ..user_interface import user_interface_impl as ui
from ..update_flags import DataUpdate

@dataclass(frozen=True)
class SimpleShopHistory:
    # trips_taken: ((trip_id, (start_date, end_date), num_items_bought))
    trips_taken: tuple[tuple[int, tuple[date, date], int]]

class DetailedShopHistory:
    # ingredients_bought: (ExistingIngredient, qty)
    ingredients_bought: tuple[il.ExistingIngredient, float]

class ShopHistoryManager:

    def get_detailed_trip(self, tripID: int):
        """Gives the history of a given trip"""
        # TODO: Pulls up a specific shopping trip
    
    def get_simple_trips(self, 
                          start_date: date | None = None,
                          end_date: date | None = None,
                          ):
        """Gives a list of simple shopping list data"""
        if start_date is not None and end_date is not None:
            history = shistory_query.run_select(group_by=True,filter_value=(start_date.isoformat(), end_date.isoformat()), filter_column='date')
        else:
            history = shistory_query.run_select(group_by=True)  # Group by is used to give the number of items bought
        # TODO: Package up information for front end into SimpleShopHistory
# path: src/states/states.py
from aiogram.fsm.state import State, StatesGroup

class ProductState(StatesGroup):
    name = State()
    unit = State()
    confirm = State()

class ProductEditState(StatesGroup):
    prod_id = State()
    waiting_for_name = State()
    waiting_for_price = State()
    waiting_for_unit = State()
    confirm_update = State()

class DishState(StatesGroup):
    name = State()
    meal_type = State()
    category = State()
    confirm = State()

class DishEditState(StatesGroup):
    dish_id = State()
    waiting_for_new_mt = State()

class RecipeState(StatesGroup):
    dish_id = State()
    select_product = State()
    current_prod_id = State()
    amount = State()
    ingredients = State()

class MenuState(StatesGroup):
    select_date = State()
    select_meal_type = State()
    selecting_items = State()
    ask_second_dish = State()
    ask_extra = State()             # Qo'shimcha bormi?
    select_tolma_main_cat = State() # Tolma choy asosiy bo'limi
    ask_drink = State()             # Ichimlik bormi?
    select_bread = State()
    confirm = State()

class BranchState(StatesGroup):
    name = State()
    count = State()
    sheet_name = State()
    topic_id = State()
    confirm = State()
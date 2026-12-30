"""The stories of the test files, one module for each file."""

from typing import List

from writer import Story

from . import basic, impossible, long_history, loss_pots, sales, special, transfers


def all_stories() -> List[Story]:
    return [module.story() for module in (basic, transfers, special, long_history, loss_pots, sales, impossible)]

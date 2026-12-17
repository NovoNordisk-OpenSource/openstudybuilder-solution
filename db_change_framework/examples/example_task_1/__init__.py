"""Reference example task — the worked example shipped with the framework.

When authoring a new task, copy this package, rename the directory and class,
and edit the docstrings + Cypher to match your correction.
"""

from .task import ExampleTask1

CORRECTION = ExampleTask1()

__all__ = ["CORRECTION", "ExampleTask1"]

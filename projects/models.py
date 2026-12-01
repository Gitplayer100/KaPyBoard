"""KaPyBoard Domain Models.

This module implements the core Object-Oriented Programming (OOP) structure:
- Encapsulation: validated title properties (@property, @title.setter)
- Inheritance: PersonalTask inherits from Task, ChecklistItem/Column/Project inherit from Titled
- Polymorphism: overridden details() and is_completed() methods in PersonalTask
- Composition: Project has a Board, Board has Columns, Column has PersonalTasks, PersonalTask has ChecklistItems
- Serialization: to_dict() and from_dict() for JSON persistence
"""

from abc import ABC, abstractmethod
from datetime import date
from Exception import (
    CorruptDataError,
    InvalidBoardStateError,
    KPBException,
    PersistenceError,
    ProjectNotFoundError,
    ValidationError,
)

MAX_LEN = 40
MAX_DESCRIPTION_LEN = 120
MAX_BOARDS = 12


def clean_text(text, label):
    """Trim string and enforce presence and length constraints."""
    if text is None:
        raise ValidationError(f"{label} cannot be empty.")
    text = str(text).strip()
    if not text:
        raise ValidationError(f"{label} cannot be empty.")
    if len(text) > MAX_LEN:
        raise ValidationError(f"{label} cannot exceed {MAX_LEN} characters.")
    return text

# Domain Classes

class Titled:
    """Base class providing encapsulated title management with validation."""
    label = "Title"

    def __init__(self, title):
        self.title = title

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        self._title = clean_text(value, self.label)


class ChecklistItem(Titled):
    """A single subtask item inside a task checklist."""
    label = "Checklist item"

    def __init__(self, title, done=False):
        super().__init__(title)
        self.done = bool(done)

    def toggle(self):
        """Toggle completion status."""
        self.done = not self.done

    def to_dict(self):
        return {"title": self.title, "done": self.done}

    @classmethod
    def from_dict(cls, data):
        return ChecklistItem(title=data["title"], done=data.get("done", False))


class Task(Titled, ABC):
    """Abstract base class for all task types."""
    label = "Task title"

    @abstractmethod
    def details(self):
        """Return a formatted string describing the task status."""

    def is_completed(self):
        """Return True if the task is finished."""
        return False


class PersonalTask(Task):
    """A standard personal task containing a collection of checklist items."""

    PRIORITIES = ("Low", "Medium", "High")

    def __init__(self, title, priority="Medium", due_date=None, done=False, description=""):
        super().__init__(title)
        self.items = []
        self.priority = priority
        self.due_date = due_date
        self.done = bool(done)
        self.description = description

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        if not isinstance(value, str) or not value.strip().isprintable():
            raise ValidationError("Description must be a single line of text.")
        description = value.strip()
        if len(description) > MAX_DESCRIPTION_LEN:
            raise ValidationError(f"Description cannot exceed {MAX_DESCRIPTION_LEN} characters.")
        self._description = description

    @property
    def priority(self):
        return self._priority

    @priority.setter
    def priority(self, value):
        if isinstance(value, int) and not isinstance(value, bool):
            if 1 <= value <= 10:
                self._priority = str(value)
                return
            raise ValidationError("Priority must be 1-10 or Low, Medium, or High.")
        if not isinstance(value, str):
            raise ValidationError("Priority must be 1-10 or Low, Medium, or High.")
        cleaned = value.strip()
        if cleaned.isdigit() and 1 <= int(cleaned) <= 10:
            self._priority = str(int(cleaned))
            return
        normalized = cleaned.title()
        if normalized in self.PRIORITIES:
            self._priority = normalized
            return
        raise ValidationError("Priority must be 1-10 or Low, Medium, or High.")

    @property
    def due_date(self):
        return self._due_date

    @due_date.setter
    def due_date(self, value):
        if value is not None and str(value).strip() != "":
            if not isinstance(value, str):
                raise ValidationError("Due date must use YYYY-MM-DD format.")
            cleaned = value.strip()
            try:
                date.fromisoformat(cleaned)
            except ValueError:
                raise ValidationError("Invalid due date. Use YYYY-MM-DD format.")
            self._due_date = cleaned
        else:
            self._due_date = None

    def add_item(self, title):
        """Add a new checklist item (starts as uncompleted)."""
        item = ChecklistItem(title)
        self.items.append(item)
        return item

    def remove_item(self, index):
        if 0 <= index < len(self.items):
            del self.items[index]

    def toggle(self):
        """Toggle task completion status."""
        self.done = not self.done

    def details(self):
        """Polymorphic implementation of status details."""
        if not self.items:
            return "done" if self.done else "no list items yet"
        completed = sum(1 for item in self.items if item.done)
        return f"{completed}/{len(self.items)} items done"

    def is_completed(self):
        """Polymorphic implementation of completion check."""
        return self.done

    def to_dict(self):
        return {
            "type": "personal",
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "due_date": self.due_date,
            "done": self.done,
            "items": [item.to_dict() for item in self.items]
        }

    @classmethod
    def from_dict(cls, data):
        items = [ChecklistItem.from_dict(item_data) for item_data in data.get("items", [])]
        done = data["done"] if "done" in data else (bool(items) and all(item.done for item in items))
        task = PersonalTask(
            title=data["title"],
            priority=data.get("priority", "Medium"),
            due_date=data.get("due_date"),
            done=done,
            description=data.get("description", ""),
        )
        task.items = items
        return task


class Column(Titled):
    label = "Board name"

    def __init__(self, title):
        super().__init__(title)
        self.tasks = []

    def add_task(self, title):
        task = PersonalTask(title)
        self.tasks.append(task)
        return task

    def remove_task(self, index):
        if 0 <= index < len(self.tasks):
            del self.tasks[index]

    def to_dict(self):
        return {
            "title": self.title,
            "tasks": [task.to_dict() for task in self.tasks]
        }

    @classmethod
    def from_dict(cls, data):
        column = Column(title=data["title"])
        for task_data in data.get("tasks", []):
            column.tasks.append(PersonalTask.from_dict(task_data))
        return column


class Board:

    def __init__(self, columns=None):
        self.columns = []
        default_names = columns if columns is not None else ["To-Do", "In Progress", "Done"]
        for name in default_names:
            self.columns.append(Column(name))

    def add_column(self, title):
        if len(self.columns) >= MAX_BOARDS:
            raise InvalidBoardStateError(f"A project can have up to {MAX_BOARDS} boards.")
        column = Column(title)
        self.columns.append(column)
        return column

    def remove_column(self, index):
        if len(self.columns) <= 1:
            raise InvalidBoardStateError("A project needs at least one board.")
        if 0 <= index < len(self.columns):
            del self.columns[index]
        assert len(self.columns) >= 1, "Board must always maintain at least one column."

    def rename_column(self, index, new_title):
        if 0 <= index < len(self.columns):
            self.columns[index].title = new_title
        else:
            raise InvalidBoardStateError("Invalid column index.")

    def move_task(self, source_index, task_index, destination_index):
        """Transfer the existing task to the end of another column."""
        if not all(type(index) is int for index in (source_index, task_index, destination_index)):
            raise InvalidBoardStateError("Column and task indices must be integers.")
        if not (0 <= source_index < len(self.columns) and 0 <= destination_index < len(self.columns)):
            raise InvalidBoardStateError("Invalid column index.")
        if source_index == destination_index:
            raise InvalidBoardStateError("Select a different board.")

        source = self.columns[source_index]
        if not 0 <= task_index < len(source.tasks):
            raise InvalidBoardStateError("Invalid task index.")

        task = source.tasks[task_index]
        self.columns[destination_index].tasks.append(task)
        source.remove_task(task_index)
        return task

    def to_dict(self):
        return {
            "columns": [col.to_dict() for col in self.columns]
        }

    @classmethod
    def from_dict(cls, data):
        board = Board(columns=[])
        for col_data in data.get("columns", []):
            board.columns.append(Column.from_dict(col_data))
        if not board.columns:
            board.add_column("To-Do")
        assert len(board.columns) >= 1, "Loaded board must contain at least one column."
        return board


class Project(Titled):
    """Root model representing an entire Kanban project workspace."""
    label = "Project title"

    def __init__(self, title="Your Project Title"):
        super().__init__(title)
        self.board = Board()

    def to_dict(self):
        return {
            "version": 1,
            "title": self.title,
            "board": self.board.to_dict()
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise CorruptDataError("Project data must be a JSON object.")
        title = data.get("title", "Untitled Project")
        project = Project(title=title)
        if "board" in data and isinstance(data["board"], dict):
            project.board = Board.from_dict(data["board"])
        return project

"""UI Screens for KaPyBoard: MainMenu, ProjectScreen, TaskScreen, LoadScreen, HelpScreen.

Every screen extends the base Screen class, handling draw(canvas) and key(key) events.
"""
from Exception import KPBException
from models import MAX_BOARDS, MAX_LEN, Project
from storage import sanitize_filename
from UI.terminal import BOLD, CYAN, GRAY, RED, REVERSE, truncate

LOGO = [
    r" _  __         ____          ____                           _ ",
    r"| |/ /   __ _ |  _ \  _   _ | __ )   ___    __ _  _ __   __| |",
    r"| ' /   / _` || |_) || | | ||  _ \  / _ \  / _` || '__| / _` |",
    r"| . \  | (_| ||  __/ | |_| || |_) || (_) || (_| || |   | (_| |",
    r"|_|\_\  \__,_||_|     \__, ||____/  \___/  \__,_||_|    \__,_|",
    r"                      |___/                                   ",
]


def typing(text, key_press):
    """Apply one keystroke to a line of text being edited."""
    if key_press == "BACKSPACE":
        return text[:-1]
    if len(key_press) == 1 and key_press.isprintable() and len(text) < MAX_LEN:
        return text + key_press
    return text


def step(current_index, key_press, total_count):
    """Move current_index forward or backward."""
    if total_count <= 0:
        return 0
    delta = 1 if key_press in ("RIGHT", "DOWN") else -1
    return max(0, min(total_count - 1, current_index + delta))


class Screen:
    """Base class for screens."""

    def __init__(self, app):
        self.app = app
        self.term = app.term
        self.edit = None

    def run(self):
        while True:
            canvas = self.term.canvas()
            self.draw(canvas)
            self.term.draw(canvas)
            key_press = self.term.key()
            if self.key(key_press):
                return

    def info(self, *lines):
        canvas = self.term.canvas()
        self.draw(canvas)
        box_width = min(canvas.width - 4, max(map(len, lines)) + 6, 70)
        box_height = len(lines) + 4
        x = (canvas.width - box_width) // 2
        y = (canvas.height - box_height) // 2
        canvas.clear(x, y, box_width, box_height)
        canvas.box(x, y, box_width, box_height, CYAN)
        for line_index, line in enumerate(lines):
            canvas.center(y + 1 + line_index, truncate(line, box_width - 4), BOLD if line_index == 0 else "", x, box_width)
        canvas.center(y + box_height - 2, "press any key", GRAY, x, box_width)
        self.term.draw(canvas)
        self.term.key()

    def ask(self, label, text=""):
        while True:
            canvas = self.term.canvas()
            self.draw(canvas)
            box_width = min(canvas.width - 4, 60)
            x = (canvas.width - box_width) // 2
            y = canvas.height // 2 - 2
            canvas.clear(x, y, box_width, 5)
            canvas.box(x, y, box_width, 5, CYAN, title=label)
            canvas.put(x + 2, y + 2, (text + "_")[-(box_width - 4):], CYAN + BOLD)
            self.term.draw(canvas)
            key_press = self.term.key()
            if key_press == "ENTER":
                return text
            if key_press == "ESC":
                return None
            text = typing(text, key_press)

    def attempt(self, action):
        """Run an action and handle domain exceptions gracefully."""
        try:
            action()
            return True
        except (KPBException, Exception) as error:
            self.info("Cannot perform action", "", str(error))
            return False

    def title_bar(self, canvas, x, y, width, text, focused):
        editing = self.edit is not None
        canvas.box(x, y, width, 3, CYAN if (focused or editing) else GRAY)
        if editing:
            canvas.center(y + 1, (self.edit + "_")[-(width - 4):], CYAN + BOLD, x, width)
        else:
            canvas.center(y + 1, truncate(text, width - 4), CYAN + BOLD if focused else BOLD, x, width)

    def edit_key(self, key_press, save_callback):
        if key_press == "ENTER":
            new_val, self.edit = self.edit, None
            if new_val is not None and new_val.strip():
                self.attempt(lambda: save_callback(new_val.strip()))
        elif key_press == "ESC":
            self.edit = None
        else:
            self.edit = typing(self.edit, key_press)

# Main Menu Screen

MENU = ["Start project", "Load project", "Import project", "Export project", "Help", "Exit"]


class MainMenu(Screen):
    selected_index = 0

    def draw(self, canvas):
        box_width = min(canvas.width - 6, len(LOGO[0]) + 8)
        box_height = len(LOGO) + 2
        box_x = (canvas.width - box_width) // 2
        top_y = max(1, (canvas.height - (box_height + len(MENU) + 3)) // 2)

        canvas.box(box_x, top_y, box_width, box_height, GRAY)
        for row_index, row in enumerate(LOGO):
            canvas.center(top_y + 1 + row_index, row, CYAN, box_x, box_width)

        for menu_index, item in enumerate(MENU):
            row_y = top_y + box_height + 2 + menu_index
            on = (menu_index == self.selected_index)
            menu_x = (canvas.width - 16) // 2
            if on:
                canvas.put(menu_x - 2, row_y, "> ", RED + BOLD)
            canvas.put(menu_x, row_y, item, CYAN + BOLD if on else "")

    def key(self, key_press):
        if key_press in ("UP", "DOWN"):
            self.selected_index = (self.selected_index + (1 if key_press == "DOWN" else -1)) % len(MENU)
        elif key_press == "ESC":
            return True
        elif key_press == "ENTER":
            item = MENU[self.selected_index].strip().lower()
            if item == "start project":
                self.app.project = Project("Your Project Title")
                ProjectScreen(self.app).run()
            elif item == "load project":
                LoadScreen(self.app).run()
            elif item == "import project":
                self.import_project()
            elif item == "export project":
                self.export_project()
            elif item == "help":
                HelpScreen(self.app).run()
            elif item == "exit":
                return True
        return False

    def import_project(self):
        available = self.app.storage.list_import_files()
        if not available:
            self.info("No Import Files Found", "", "Place your .json file(s) inside:", "projects/project_imports/")
            return
        try:
            imported = self.app.storage.import_from_imports_folder()
            if imported:
                self.app.project = imported[0]
                self.info("Import Successful", "", f"Imported {len(imported)} project(s):", ", ".join(f"'{p.title}'" for p in imported))
                ProjectScreen(self.app).run()
        except Exception as error:
            self.info("Import Failed", "", str(error))

    def export_project(self):
        project_to_export = self.app.project
        if not project_to_export:
            saved_list = self.app.storage.list_projects()
            if not saved_list:
                self.info("Export Failed", "", "No saved projects exist.")
                return
            project_name = self.ask("Export project name", saved_list[0])
            if not project_name:
                return
            try:
                project_to_export = self.app.storage.load_project(project_name)
            except Exception as error:
                self.info("Export Failed", "", str(error))
                return
        try:
            exported_name = self.app.storage.export_project(project_to_export)
            self.info("Project Exported", "", "Saved to: project_exports/project_json/", f"{exported_name}.json")
        except Exception as error:
            self.info("Export Failed", "", str(error))

# Load Screen

LOAD_BAR = ["Delete project", "RETURN"]


class LoadScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.selected_index = 0
        self.scroll_offset = 0
        self.focus = "list"
        self.bar_index = 0
        self.deleting = False
        self.files = self._refresh_files()
        if not self.files:
            self.focus, self.bar_index = "bar", 1

    def _refresh_files(self):
        try:
            return self.app.storage.list_projects()
        except Exception:
            return []

    def draw(self, canvas):
        self.files = self._refresh_files()
        box_width = min(canvas.width - 10, 64)
        box_x = (canvas.width - box_width) // 2
        cap = max(1, (canvas.height - 9) // 3)
        box_height = cap * 3 + 4
        y_bottom = box_height + 1

        button_delete = "Delete project"
        button_return = " RETURN "
        separator = " | "
        total_buttons_width = len(button_delete) + len(separator) + len(button_return)
        buttons_x = box_x + box_width - total_buttons_width

        if not self.files:
            canvas.box(box_x, (canvas.height - 10) // 2, box_width, 8, GRAY)
            canvas.center((canvas.height - 10) // 2 + 2, "(No saved projects found)", CYAN + BOLD, box_x, box_width)
            return_button_style = CYAN + BOLD + REVERSE if (self.focus == "bar" and self.bar_index == 1) else BOLD
            canvas.put(buttons_x + len(button_delete) + len(separator), y_bottom, button_return, return_button_style)
            return

        self.scroll_offset = max(0, min(max(self.scroll_offset, self.selected_index - cap + 1), self.selected_index, len(self.files) - cap))
        canvas.box(box_x, 0, box_width, box_height, RED if self.deleting else GRAY)
        if self.scroll_offset > 0:
            canvas.center(1, "^", CYAN + BOLD, box_x, box_width)

        for file_index in range(self.scroll_offset, min(len(self.files), self.scroll_offset + cap)):
            row_y = 2 + (file_index - self.scroll_offset) * 3
            on = (file_index == self.selected_index)
            if self.deleting and on:
                box_style, text_style = RED, RED + BOLD + REVERSE
            elif on and self.focus == "list":
                box_style, text_style = CYAN, CYAN + BOLD
            elif on:
                box_style, text_style = GRAY, CYAN
            else:
                box_style, text_style = GRAY, ""
            canvas.box(box_x + 2, row_y, box_width - 4, 3, box_style)
            canvas.put(box_x + 4, row_y + 1, truncate(self.files[file_index], box_width - 8), text_style)

        if self.scroll_offset + cap < len(self.files):
            canvas.center(box_height - 2, "v", CYAN + BOLD, box_x, box_width)

        canvas.put(box_x, y_bottom, "save files to load projects", GRAY)
        delete_button_focused = (self.focus == "bar" and self.bar_index == 0)
        return_button_focused = (self.focus == "bar" and self.bar_index == 1)
        delete_button_style = (RED + BOLD + REVERSE if delete_button_focused else RED + BOLD) if self.deleting else (CYAN + BOLD + REVERSE if delete_button_focused else "")
        return_button_style = CYAN + BOLD + REVERSE if return_button_focused else BOLD

        canvas.put(buttons_x, y_bottom, button_delete, delete_button_style)
        canvas.put(buttons_x + len(button_delete), y_bottom, separator, GRAY)
        canvas.put(buttons_x + len(button_delete) + len(separator), y_bottom, button_return, return_button_style)

    def key(self, key_press):
        if key_press == "ESC":
            if self.deleting:
                self.deleting = False
                return False
            if self.focus == "bar":
                self.focus = "list"
                return False
            return True

        if self.deleting:
            if key_press in ("UP", "DOWN"):
                self.selected_index = step(self.selected_index, key_press, len(self.files))
            elif key_press in ("d", "D"):
                self.deleting = False
            elif key_press == "ENTER" and self.files:
                target_name = self.files[self.selected_index]
                try:
                    self.app.storage.delete_project(target_name)
                    self.files = self._refresh_files()
                    self.selected_index = max(0, min(self.selected_index, len(self.files) - 1))
                    self.deleting = False
                    self.info(f"Deleted '{target_name}.json'")
                    if not self.files:
                        self.focus, self.bar_index = "bar", 1
                except Exception as error:
                    self.info("Delete Failed", "", str(error))
            return False

        if self.focus == "list":
            if key_press in ("d", "D") and self.files:
                self.deleting = True
            elif key_press == "UP":
                self.selected_index = max(0, self.selected_index - 1)
            elif key_press == "DOWN":
                if self.selected_index < len(self.files) - 1:
                    self.selected_index += 1
                else:
                    self.focus, self.bar_index = "bar", 0
            elif key_press == "ENTER" and self.files:
                try:
                    self.app.project = self.app.storage.load_project(self.files[self.selected_index])
                    ProjectScreen(self.app).run()
                    return True
                except Exception as error:
                    self.info("Load Failed", "", str(error))
        else:
            if key_press in ("LEFT", "RIGHT"):
                self.bar_index = step(self.bar_index, key_press, len(LOAD_BAR))
            elif key_press == "UP" and self.files:
                self.focus, self.selected_index = "list", len(self.files) - 1
            elif key_press == "ENTER":
                if self.bar_index == 0:
                    if self.files:
                        self.deleting, self.focus = True, "list"
                    else:
                        self.info("No saved projects found.")
                else:
                    return True
        return False

# Help Screen

class HelpScreen(Screen):
    def draw(self, canvas):
        box_width = min(canvas.width - 6, 70)
        box_height = min(canvas.height - 4, 22)
        box_x = (canvas.width - box_width) // 2
        box_y = (canvas.height - box_height) // 2
        canvas.box(box_x, box_y, box_width, box_height, CYAN, title="Help & Controls")
        canvas.center(box_y + 1, "Press Esc to return", GRAY, box_x, box_width)
        guides = [
            ("[Main Menu]", [("Up / Down", "Move between options"), ("Enter", "Select option"), ("Esc", "Exit")]),
            ("[Kanban Board]", [
                ("< / >", "Navigate boards"),
                ("Up", "Edit title"),
                ("Enter", "Open tasks"),
                ("Down", "Menu bar"),
                ("Rename Board", "Change board name"),
                ("Move Board", "Change board position"),
                ("Move Task", "Transfer task to another board"),
            ]),
            ("[Task Checklist]", [("Up / Down", "Move items"), ("Enter / Space", "Toggle [x]"), ("Down", "Menu bar")]),
        ]
        y = box_y + 3
        for header, binds in guides:
            canvas.put(box_x + 2, y, header, CYAN + BOLD)
            y += 1
            for k_text, desc in binds:
                canvas.put(box_x + 4, y, f"{k_text:<15} : {desc}", BOLD)
                y += 1
            y += 1

    def key(self, key_press):
        return True

# Project Screen (Kanban Board)

BAR = ["Add Tasks", "Delete Tasks", "Add Board", "Delete Board", "Rename Board", "Move Board", "Move Task", "Save Project", "Exit"]


class ProjectScreen(Screen):
    def __init__(self, app):
        super().__init__(app)
        self.project = app.project
        self.board = app.project.board
        self.focus = "board"
        self.board_index = 0
        self.task_index = 0
        self.bar_index = 0
        self.scroll_offset = 0
        self.inboard = False
        self.mode = None
        self.delete_board_index = 0
        self.delete_task_index = 0
        self.scroll = {}

    def draw(self, canvas):
        columns = self.board.columns
        total_columns = len(columns)
        lay = self.app.layout
        width = canvas.width - 4
        height = canvas.height - 7

        self.title_bar(canvas, 2, 0, width, self.project.title, self.focus == "title")
        shown = min(3, total_columns)
        self.scroll_offset = max(0, min(max(self.scroll_offset, self.board_index - shown + 1), self.board_index, total_columns - shown))

        current_board, current_task = (
            (self.delete_board_index, self.delete_task_index) if self.mode == "task"
            else (self.board_index, self.task_index) if self.inboard
            else (None, None)
        )

        for column_index, x, y, board_width, board_height in lay.rectangle(total_columns, width, 3, height, self.scroll_offset):
            red = (self.mode == "board" and column_index == self.delete_board_index) or (self.mode == "task" and column_index == current_board)
            border = RED if red else CYAN if (self.focus == "board" and column_index == self.board_index and not self.mode) else GRAY
            self.draw_column(canvas, columns[column_index], column_index + 1, x, y, board_width, board_height, border, current_task if column_index == current_board else None)

        if self.scroll_offset > 0:
            canvas.put(0, 3 + height // 2, "<", CYAN + BOLD)
        if self.scroll_offset + shown < total_columns:
            canvas.put(canvas.width - 1, 3 + height // 2, ">", CYAN + BOLD)

        by = canvas.height - 4
        canvas.box(2, by, width, 3, CYAN if self.focus == "bar" else GRAY)
        separator = " | "
        total_width = sum(len(name) for name in BAR) + len(separator) * (len(BAR) - 1)
        x = 2 + max(1, (width - total_width) // 2)
        for action_index, name in enumerate(BAR):
            on = (self.focus == "bar" and action_index == self.bar_index)
            canvas.put(x, by + 1, name, CYAN + BOLD + REVERSE if on else "")
            x += len(name)
            if action_index < len(BAR) - 1:
                canvas.put(x, by + 1, separator, GRAY)
                x += len(separator)

    def draw_column(self, canvas, column, column_number, x, y, width, height, border, selected_task_index):
        canvas.box(x, y, width, height, border, truncate(column.title, width - 6), border + BOLD)
        cap = (height - 2) // 3
        if cap < 1 or width < 10:
            return
        if not column.tasks:
            canvas.center(y + height // 2, "(empty)", GRAY, x, width)
            return

        off = self.scroll.get(id(column), 0)
        if selected_task_index is not None:
            off = min(max(off, selected_task_index - cap + 1), selected_task_index)
        off = self.scroll[id(column)] = max(0, min(off, len(column.tasks) - cap))

        for task_index in range(off, min(len(column.tasks), off + cap)):
            sel = (selected_task_index == task_index)
            red = (self.mode == "task")
            style = (RED + BOLD + REVERSE if sel else RED) if red else (CYAN + BOLD if sel else "")
            ty = y + 1 + (task_index - off) * 3
            canvas.box(x + 1, ty, width - 2, 3, RED if red else CYAN if sel else "")
            canvas.put(x + 3, ty + 1, truncate(column.tasks[task_index].title, width - 6), style)

        if off > 0:
            canvas.put(x + width - 3, y, "^", border + BOLD)
        if off + cap < len(column.tasks):
            canvas.put(x + width - 3, y + height - 1, "v", border + BOLD)

    def key(self, key_press):
        columns = self.board.columns
        total_columns = len(columns)

        if self.edit is not None:
            self.edit_key(key_press, lambda text: setattr(self.project, "title", text))
            return False

        if self.mode == "board":
            self.key_delete_board(key_press)
            return False

        if self.mode == "task":
            self.key_delete_task(key_press, columns)
            return False

        if key_press == "ESC":
            if self.inboard:
                self.inboard = False
                return False
            return True

        if self.focus == "title":
            if key_press == "DOWN":
                self.focus = "board"
            elif key_press == "ENTER":
                self.edit = self.project.title

        elif self.focus == "board":
            if self.inboard:
                self.key_inside(key_press, columns, total_columns)
            else:
                self.key_boards(key_press, columns, total_columns)

        else:
            return self.key_bar(key_press, columns, total_columns)

        return False

    def key_boards(self, key_press, columns, total_columns):
        if key_press in ("LEFT", "RIGHT"):
            self.board_index = step(self.board_index, key_press, total_columns)
        elif key_press == "UP":
            self.focus = "title"
        elif key_press == "DOWN":
            self.focus = "bar"
        elif key_press == "ENTER":
            if columns[self.board_index].tasks:
                self.inboard, self.task_index = True, 0
            else:
                self.info("This board has no tasks yet.")

    def key_inside(self, key_press, columns, total_columns):
        tasks = columns[self.board_index].tasks
        if key_press in ("UP", "DOWN"):
            self.task_index = step(self.task_index, key_press, len(tasks))
        elif key_press in ("LEFT", "RIGHT"):
            self.board_index = step(self.board_index, key_press, total_columns)
            other = columns[self.board_index].tasks
            self.task_index = min(self.task_index, len(other) - 1)
            self.inboard = bool(other)
        elif key_press == "ENTER":
            TaskScreen(self.app, tasks[self.task_index]).run()

    def key_bar(self, key_press, columns, total_columns):
        if key_press in ("LEFT", "RIGHT"):
            self.bar_index = step(self.bar_index, key_press, len(BAR))
        elif key_press == "UP":
            self.focus = "board"
        elif key_press == "ENTER":
            action = BAR[self.bar_index].strip().lower()
            if action == "add tasks":
                title = self.ask(f"New task -> {columns[self.board_index].title}")
                if title:
                    self.attempt(lambda: columns[self.board_index].add_task(title))
            elif action == "delete tasks":
                cols_with_tasks = [index for index, c in enumerate(columns) if c.tasks]
                if not cols_with_tasks:
                    self.info("Nothing to delete.", "", "No board currently contains tasks.")
                else:
                    self.delete_board_index = self.board_index = min(cols_with_tasks, key=lambda idx: abs(idx - self.board_index))
                    self.mode, self.delete_task_index, self.inboard = "task", 0, False
            elif action == "add board":
                if total_columns >= MAX_BOARDS:
                    self.info("Board limit reached.")
                else:
                    name = self.ask("New board name")
                    if name is not None:
                        assigned_name = name.strip() or f"Board {total_columns + 1}"
                        if self.attempt(lambda: self.board.add_column(assigned_name)):
                            self.board_index = total_columns
            elif action == "delete board":
                if total_columns <= 1:
                    self.info("A project must maintain at least one board.")
                else:
                    self.mode, self.delete_board_index, self.inboard = "board", self.board_index, False
        
            # Renames the selected board
            elif action == "rename board":
                name = self.ask("New board name")
                if name:
                    self.attempt(lambda: self.board.rename_column(self.board_index, name))

            # Moves the selected board to another position
            elif action == "move board":
                if total_columns <= 1:
                    self.info("There are no other boards to move.")
                else:
                    destination = self.ask(
                        f"Move board to position (1-{total_columns})"
                    )
                    if destination and destination.isdigit():
                        position = int(destination) - 1
                        if 0 <= position < total_columns:
                            if self.attempt(lambda: self.board.move_column(
                                self.board_index, position
                            )):
                                self.board_index = position
                        else:
                            self.info("Invalid board position.")

            # Moves a task to another board
            elif action == "move task":
                source_tasks = columns[self.board_index].tasks
                if not source_tasks:
                    self.info("This board has no tasks to move.")
                else:
                    task_number = self.ask(
                        f"Task number to move (1-{len(source_tasks)})"
                    )
                    if task_number and task_number.isdigit():
                        task_index = int(task_number) - 1

                        if not 0 <= task_index < len(source_tasks):
                            self.info("Invalid task number.")
                        else:
                            destination = self.ask(
                                f"Destination board (1-{total_columns})"
                            )
                            if destination and destination.isdigit():
                                destination_index = int(destination) - 1

                                if not 0 <= destination_index < total_columns:
                                    self.info("Invalid destination board.")
                                elif destination_index == self.board_index:
                                    self.info("Choose a different board.")
                                else:
                                    self.attempt(lambda: self.board.move_task(
                                        self.board_index,
                                        task_index,
                                        destination_index
                                    ))
            elif action == "save project":
                self.save_project()
            elif action == "exit":
                return True
        return False

    def save_project(self):
        default_name = sanitize_filename(self.project.title)
        save_name = self.ask("Save Project As", default_name)
        if save_name is not None:
            target_name = sanitize_filename(save_name.strip() or default_name)
            try:
                saved_name = self.app.storage.save_project(self.project, target_name)
                try:
                    self.project.title = saved_name
                except Exception:
                    pass
                self.info(f"Saved to: project_saves/{saved_name}.json", f"Exported to: project_exports/project_json/{saved_name}.json")
            except Exception as error:
                self.info("Save Failed", "", str(error))

    def key_delete_board(self, key_press):
        if key_press == "ESC":
            self.mode = None
        elif key_press in ("LEFT", "RIGHT"):
            self.delete_board_index = step(self.delete_board_index, key_press, len(self.board.columns))
        elif key_press == "ENTER":
            if self.attempt(lambda: self.board.remove_column(self.delete_board_index)):
                if len(self.board.columns) <= 1:
                    self.mode = None
        self.board_index = self.delete_board_index = min(self.delete_board_index, len(self.board.columns) - 1)

    def key_delete_task(self, key_press, columns):
        column = columns[self.delete_board_index]
        if key_press == "ESC":
            self.mode = None
        elif key_press in ("UP", "DOWN"):
            self.delete_task_index = step(self.delete_task_index, key_press, len(column.tasks))
        elif key_press in ("LEFT", "RIGHT"):
            order = range(self.delete_board_index - 1, -1, -1) if key_press == "LEFT" else range(self.delete_board_index + 1, len(columns))
            next_column_index = next((index for index in order if columns[index].tasks), None)
            if next_column_index is not None:
                self.delete_board_index = self.board_index = next_column_index
                self.delete_task_index = min(self.delete_task_index, len(columns[next_column_index].tasks) - 1)
        elif key_press == "ENTER":
            column.remove_task(self.delete_task_index)
            cols_with_tasks = [index for index, c in enumerate(columns) if c.tasks]
            if column.tasks:
                self.delete_task_index = min(self.delete_task_index, len(column.tasks) - 1)
            elif cols_with_tasks:
                self.delete_board_index = self.board_index = min(cols_with_tasks, key=lambda idx: abs(idx - self.delete_board_index))
                self.delete_task_index = 0
            else:
                self.mode = None

# Task Screen

TASK_BOTTOM = ["Add list", "Delete lists", "RETURN"]


class TaskScreen(Screen):
    def __init__(self, app, task):
        super().__init__(app)
        self.task = task
        self.focus = "list" if task.items else "title"
        self.list_index = 0
        self.scroll_offset = 0
        self.bar_index = 0
        self.deleting = False

    def draw(self, canvas):
        task, items = self.task, self.task.items
        width = canvas.width - 4
        height = canvas.height - 6
        self.title_bar(canvas, 2, 0, width, task.title, self.focus == "title")
        canvas.box(2, 3, width, height, RED if self.deleting else CYAN if self.focus == "list" else GRAY, title=f"Tasks lists  ({task.details()})")

        cap = height - 4
        self.scroll_offset = max(0, min(max(self.scroll_offset, self.list_index - cap + 1), self.list_index, len(items) - cap))
        if not items:
            canvas.put(5, 6, "(no items yet)", GRAY)

        for item_index in range(self.scroll_offset, min(len(items), self.scroll_offset + cap)):
            sel = (item_index == self.list_index)
            on = sel and (self.deleting or self.focus == "list")
            style = (RED + BOLD + REVERSE if sel else RED) if self.deleting else (CYAN + BOLD if on else (GRAY if items[item_index].done else ""))
            mark = "x" if items[item_index].done else " "
            canvas.put(5, 5 + item_index - self.scroll_offset, truncate(("> " if on else "  ") + f"[{mark}] " + items[item_index].title, width - 10), style)

        y = canvas.height - 3
        for button_index, (name, x) in enumerate(zip(TASK_BOTTOM, (4, 15, canvas.width - 12))):
            canvas.put(x, y, f" {name} " if button_index == 2 else name, CYAN + BOLD + REVERSE if (self.focus == "bar" and button_index == self.bar_index) else (BOLD if button_index == 2 else ""))
        canvas.put(13, y, "|", GRAY)

    def key(self, key_press):
        items = self.task.items
        if self.edit is not None:
            self.edit_key(key_press, lambda text: setattr(self.task, "title", text))
            return False

        if self.deleting:
            if key_press == "ESC":
                self.deleting = False
            elif key_press in ("UP", "DOWN"):
                self.list_index = step(self.list_index, key_press, len(items))
            elif key_press == "ENTER" and items:
                self.task.remove_item(self.list_index)
                if items:
                    self.list_index = min(self.list_index, len(items) - 1)
                else:
                    self.deleting, self.focus = False, "title"
            return False

        if key_press == "ESC":
            return True

        if self.focus == "title":
            if key_press == "DOWN":
                self.focus = "list" if items else "bar"
            elif key_press == "ENTER":
                self.edit = self.task.title
        elif self.focus == "list":
            if key_press == "UP":
                if self.list_index > 0:
                    self.list_index -= 1
                else:
                    self.focus = "title"
            elif key_press == "DOWN":
                if self.list_index < len(items) - 1:
                    self.list_index += 1
                else:
                    self.focus = "bar"
            elif key_press in ("ENTER", " ") and items:
                items[self.list_index].toggle()
        else:
            if key_press in ("LEFT", "RIGHT"):
                self.bar_index = step(self.bar_index, key_press, len(TASK_BOTTOM))
            elif key_press == "UP":
                self.focus, self.list_index = ("list" if items else "title"), max(0, len(items) - 1)
            elif key_press == "ENTER":
                if self.bar_index == 0:
                    text = self.ask("New checklist item")
                    if text and text.strip():
                        if self.attempt(lambda: self.task.add_item(text.strip())):
                            self.focus, self.list_index = "list", len(self.task.items) - 1
                elif self.bar_index == 1 and items:
                    self.deleting = True
                else:
                    return True
        return False

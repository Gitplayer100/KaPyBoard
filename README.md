# KaPyBoard (KPB) — Version 1.1

**Personal Project and Task Management System (PTMS)**  
*IT121AL - Computer Programming 2 (Object-Oriented Programming in Python) Capstone Project*

---

## 1. Project Overview
**KaPyBoard** is a terminal-based personal Kanban board application inspired by tools like Trello and Notion. Built specifically for simplicity, performance, and keyboard-centric productivity, KaPyBoard allows users to organize personal workflows into customizable boards, tasks, and checklists directly from the terminal without external dependencies or heavy GUI overhead.

---

## 2. Key Features

- **Interactive Terminal UI (TUI):**
  - Smooth, flicker-free ANSI canvas rendering.
  - Arrow-key navigation (`UP`, `DOWN`, `LEFT`, `RIGHT`), `Enter` to open/select, and `Esc` to go back or cancel.
  - Responsive terminal layout with dynamic resize detection.
- **Kanban Workspace Management:**
  - Create and edit project titles inline.
  - Add, navigate, **rename** (by board number), and delete workflow boards/columns (e.g., *To-Do*, *In Progress*, *Done*).
  - Press `Enter` on any board to open its task list directly.
- **Task, Priority & Due Date Management:**
  - Create, delete, and toggle tasks (`[x]` / `[ ]`) inside each board's full-screen task list (`TaskScreen`).
  - Completed tasks display progress counts (`x/y done`) and appear dimmed on the Kanban board overview.
  - Assign task **Priority** (`1–10` or `Low`, `Medium`, `High`) and **Due Date** (`YYYY-MM-DD` validated via step-by-step Year, Month, Day prompts).
- **Safer JSON Persistence & File Management:**
  - **Dedicated Save & Automatic Export:** Saving a project persists it to project_saves/ and automatically exports a copy to project_exports/project_json/.
  - **Safer Persistence:** Safe file writes (via temporary files and os.replace) to prevent corrupted saves.
  - **Load Project Screen:** Dynamic project listing (displaying project names cleanly without .json extensions).
  - **Delete Project & RETURN Controls:** Placed outside the bottom-right border of the load screen with safe file deletion.
  - **Folder-Based JSON Import:** Checks project_imports/ for .json files and imports them directly into project_saves/ without external file dialogs.
  - **Folder-Based JSON Export:** Standalone export option on the main menu to automatically export the active or selected project to project_exports/project_json/.

---

## 3. Object-Oriented Programming (OOP) Architecture

KaPyBoard is structured around formal OOP principles:

| OOP Principle | Implementation in KaPyBoard | Domain Benefit |
| :--- | :--- | :--- |
| **Abstraction** | Abstract base class `Task(Titled, ABC)` defines abstract method `details()` using Python's `abc` module. | Enforces a consistent task interface across subclasses. |
| **Encapsulation** | `Titled` base class with `@property` / `@title.setter` (`MAX_LEN = 40`, non-empty) plus `PersonalTask` `@priority` (`1–10` or `Low/Medium/High`) and `@due_date` (`YYYY-MM-DD`) setters. | Prevents corrupted or invalid entity states across the system. |
| **Inheritance** | `Task(Titled, ABC)`, `PersonalTask(Task)`, `ChecklistItem(Titled)`, `Column(Titled)`, `Project(Titled)`, and `KPBException` hierarchy. | Promotes clean hierarchy, code reusability, and intuitive class models. |
| **Polymorphism** | `PersonalTask` overrides `details()` and `is_completed()`, and provides `toggle()` for task completion state. | Allows UI components to interact with task objects through a unified interface. |
| **Composition & Aggregation** | `Project` contains `Board`; `Board` manages `Column`s; `Column` owns `PersonalTask`s; `PersonalTask` owns `ChecklistItem`s. | Faithfully models the structural containment hierarchy of a Kanban board. |
| **Custom Exceptions** | `KPBException`, `ValidationError`, `InvalidBoardStateError`, `PersistenceError`, `ProjectNotFoundError`, `CorruptDataError`. | Provides robust domain error handling that prevents runtime CLI crashes. |

---

## 4. Project Directory Structure

```text
KaPyBoard/
├── run_kapyboard.bat          # Windows launcher
├── run_kapyboard.command      # macOS Terminal launcher
├── README.md                  # Project documentation & defense guide
├── LICENSE                    # Project license (MIT License moment)
└── projects/
    ├── main.py                # Main application entry point & App state
    ├── Exception.py           # Custom exception hierarchy (Module 10 Capstone requirement)
    ├── models.py              # Domain models (OOP inheritance, encapsulation, polymorphism)
    ├── storage.py             # JSON persistence engine
    ├── project_saves          # Saved JSON project files
    ├── project_exports        # Exported project JSON files
    ├── project_imports        # Folder for JSON files to import
    ├── test/
    │   └── test.py            # Automated unittest suite (12 test cases)
    └── UI/
        ├── layout.py          # Three-column board layout (The Kanban Board Layout inspired by Notion/Trello)
        ├── terminal.py        # ANSI Canvas, raw input handling, screen buffer
        └── screens.py         # All Screen codes (MainMenu, ProjectScreen, TaskScreen, LoadScreen, HelpScreen)
```

---

## 5. System Requirements & Installation

- **Language:** Python 3.10 or newer (tested on Python 3.13)
- **Dependencies:** None (100% Python Standard Library: `abc`, `datetime`, `json`, `os`, `pathlib`, `sys`, `tempfile`, `unittest`, `msvcrt`/`termios`)
- **Supported OS:** Windows 10/11 & MacOS (Linux Untested)

### How to Run

#### Option A: Windows Batch File (For Windows)
Double-click `run_kapyboard.bat` 

#### Option B: macOS Terminal Launcher (For MacOS)

Double-click `run_kapyboard.command`

#### Option C: Visual Studio Code (VSC)
Run `projects/main.py` via VSC (Python required).

---

## 6. Controls & Keybinds

| Screen | Keybind | Action |
| :--- | :--- | :--- |
| **All Screens** | `DOWN-arrow` / `UP-arrow` / `<` / `>` | Navigate menu items, boards, and tasks |
| | `Enter` | Select menu option / Open board task list / Confirm edit |
| | `Esc` | Go back to previous screen / Cancel editing |
| **Main Menu** | `Import project` | Automatically import JSON project files from `project_imports/` |
| | `Export project` | Export active or selected project to `project_exports/project_json/` |
| | `Help` | View full keyboard navigation and controls guide |
| **Load Screen** | `DOWN-arrow` past last project | Jump to bottom buttons (`Delete project` \| `RETURN`) |
| | `Enter` on project | Load and open selected project |
| | `Delete project` | Enter project deletion mode (highlighted in red) |
| | `RETURN` | Return to main menu |
| **Project Board** | `Enter` on board | Open that board's task list (`TaskScreen`) |
| | `DOWN-arrow` from boards | Jump to bottom command bar |
| | `Add Board` | Create an additional workflow column |
| | `Delete Board` | Remove a column (minimum 1 column enforced) |
| | `Rename Board` | Choose a board number (`1–N`) and enter a new board name |
| | `Save Project` | Persist project state to JSON in `project_saves/` |
| **Task List** | `Space` / `Enter` | Toggle task completion (`[x]` / `[ ]`) |
| | `DOWN-arrow` to Bottom Bar | Navigate to `Add list`, `Delete lists`, `Edit Priority & Due Date`, `RETURN` |
| | `Add list` | Prompt and add a new task to the current board |
| | `Delete lists` | Enter task deletion mode |
| | `Edit Priority & Due Date` | Edit selected task priority (`1–10` or `Low/Medium/High`) and due date (Year / Month / Day; blank year clears) |
| | `RETURN` | Return to project board |

---

## 7. Automated Testing

KaPyBoard includes a standard-library `unittest` suite in `projects/test/test.py` with **12 test cases** verifying encapsulation, abstract `Task` enforcement, `PersonalTask` priority and calendar due-date validation, board column limits and renaming, JSON save/load persistence and error handling, and 2-screen TUI navigation.

Run tests from the repository root or `projects/` directory:
```powershell
python projects/test/test.py -v
```
Or using `unittest` discovery:
```powershell
python -m unittest discover -s projects/test -v
```

---

## 8. Known Limitations

- Designed as a single-user local terminal application without multi-user networking or user accounts (no credentials required).
- Moving tasks directly between columns and standalone task descriptions were intentionally omitted in Version 1.1 to keep the 2-screen interface focused and uncluttered.
- Keyboard raw-input handling is tested on Windows 10/11 and macOS. Raw input on Linux uses POSIX `termios` and remains untested.

---

## 9. Authors

- **Gitplayer100 (Kristoff)** — Lead Architect, TUI & Persistence Integration
- **colilifi (Ali)** — Board Management (`Board.rename_column` & UI integration)
- **nyark2 (Tecson)** — Task Priority & Due Date Feature (`PersonalTask` & UI editing)
- **Gimenezziko** — macOS Launcher & Compatibility Testing

---

## 10. AI Usage Disclosure

In compliance with the IT121AL AI Use Guidelines:

| Date | AI Tool | Purpose | What AI Suggested | Verified / Changed |
| :--- | :--- | :--- | :--- | :--- |
| Nov 2026 | Gemini | Architecture refactoring & persistence | Modular OOP layout and atomic `os.replace` JSON saves | Reviewed structure, integrated custom exceptions, tested save/load round-trips |
| Nov 2026 | Gemini | Feature integration & UI cleanup | Unified `Priority` (`1–10` / `Low–High`), ISO date validation, 2-screen `TaskScreen` flow | Replaced fragile date math with `datetime.date.fromisoformat()` and verified edge cases |
| Nov 2026 | Gemini | Automated testing & documentation | 12-case `unittest` suite and README updates | Executed all tests and verified TUI rendering on `80x24` and `120x30` |
| Dec 2026 | Codex | macOS launcher and documentation | Finder `.command` launcher with Python version checks | Verified Finder startup, keyboard navigation, JSON save/export/reload, and all 12 unit tests on macOS |

## 11. Cut Content (Bonus)
- Features that were removed : Auto Scale, Keybind Shortcut & Customization, UI Customization, Layout Settings for Board View.

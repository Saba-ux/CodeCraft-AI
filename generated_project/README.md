# Project Overview
A simple, browser‑based Todo List application that allows users to add, edit, delete, and filter tasks. All data is persisted locally using the browser’s **LocalStorage**, ensuring your tasks remain available across sessions without any backend.

# Tech Stack
- **HTML5** – Structure of the application (`index.html`)
- **CSS3** – Responsive and clean UI styling (`style.css`)
- **JavaScript (ES6)** – Interactive behavior, task management, and LocalStorage handling (`script.js`)

# Features
- Add new tasks with a title and optional description
- Mark tasks as completed/incomplete
- Edit existing tasks inline
- Delete individual tasks or clear all completed tasks
- Filter view: All / Active / Completed
- Persistent storage using LocalStorage
- Responsive design for desktop and mobile devices

# Setup Instructions
1. Clone or download the repository to your local machine.  
2. Ensure the following files are present in the same directory:  
   - `index.html`  
   - `style.css`  
   - `script.js`
3. No additional dependencies or package installations are required.

# Usage Guide
1. Open the `index.html` file in any modern web browser (Chrome, Firefox, Edge, Safari).  
2. The page automatically loads `style.css` for styling and `script.js` for all interactive functionality.  
3. Use the input field at the top to add a new todo item and press **Enter** or click the **Add** button.  
4. Interact with tasks using the checkboxes, edit icons, or delete icons.  
5. Switch between **All**, **Active**, and **Completed** filters using the navigation links at the bottom.  
6. Your tasks are saved automatically; you can close the browser or refresh the page and your list will be restored.

# LocalStorage Persistence Details
- When a task is created, edited, completed, or deleted, the entire todo list is serialized to JSON and stored under the key `todoList` in `window.localStorage`.  
- On page load, `script.js` checks for the presence of the `todoList` key. If found, it parses the JSON data and rebuilds the UI to reflect the saved state.  
- This approach ensures that all changes are saved instantly, providing a seamless experience without any server‑side components.
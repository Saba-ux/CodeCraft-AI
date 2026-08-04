// script.js
'use strict';

document.addEventListener('DOMContentLoaded', () => {
    // DOM element references
    const inputEl = document.getElementById('todo-input');
    const addBtn = document.getElementById('add-btn');
    const listEl = document.getElementById('todo-list');

    // In‑memory todo list
    let todos = [];

    // Load todos from localStorage
    const loadTodos = () => {
        const stored = localStorage.getItem('todos');
        if (stored) {
            try {
                todos = JSON.parse(stored);
                if (!Array.isArray(todos)) todos = [];
            } catch {
                todos = [];
            }
        } else {
            todos = [];
        }
    };

    // Save current todos to localStorage
    const saveTodos = () => {
        localStorage.setItem('todos', JSON.stringify(todos));
    };

    // Render a single todo item
    const renderTodo = (item, index) => {
        const li = document.createElement('li');
        li.className = 'todo-item';
        li.dataset.index = index; // for potential debugging

        // Checkbox
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.checked = !!item.completed;
        checkbox.addEventListener('change', () => toggleTodo(index));

        // Text span
        const span = document.createElement('span');
        span.textContent = item.text;
        if (item.completed) {
            span.classList.add('completed');
        }

        // Delete button
        const delBtn = document.createElement('button');
        delBtn.type = 'button';
        delBtn.textContent = 'Delete';
        delBtn.addEventListener('click', () => deleteTodo(index));

        // Assemble
        li.appendChild(checkbox);
        li.appendChild(span);
        li.appendChild(delBtn);
        listEl.appendChild(li);
    };

    // Render all todos
    const renderTodos = () => {
        listEl.innerHTML = '';
        todos.forEach((todo, idx) => renderTodo(todo, idx));
    };

    // Add a new todo from input
    const addTodo = () => {
        const text = inputEl.value.trim();
        if (!text) return;
        const newTodo = { text, completed: false };
        todos.push(newTodo);
        saveTodos();
        renderTodos();
        inputEl.value = '';
        inputEl.focus();
    };

    // Toggle completion state
    const toggleTodo = (index) => {
        if (todos[index]) {
            todos[index].completed = !todos[index].completed;
            saveTodos();
            renderTodos();
        }
    };

    // Delete a todo
    const deleteTodo = (index) => {
        if (index >= 0 && index < todos.length) {
            todos.splice(index, 1);
            saveTodos();
            renderTodos();
        }
    };

    // Event listeners for adding
    addBtn.addEventListener('click', addTodo);
    inputEl.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            addTodo();
        }
    });

    // Initial load
    loadTodos();
    renderTodos();
});
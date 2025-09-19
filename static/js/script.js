// Theme management
const themeToggle = document.getElementById('themeToggle');
const body = document.body;
const currentTheme = localStorage.getItem('theme') || 'light';

if (currentTheme === 'dark') {
    body.setAttribute('data-theme', 'dark');
    themeToggle.innerHTML = '<i class="fas fa-sun"></i>';
}

themeToggle.addEventListener('click', () => {
    toggleTheme();
});

function toggleTheme() {
    if (body.getAttribute('data-theme') === 'dark') {
        body.setAttribute('data-theme', 'light');
        localStorage.setItem('theme', 'light');
        themeToggle.innerHTML = '<i class="fas fa-moon"></i>';
    } else {
        body.setAttribute('data-theme', 'dark');
        localStorage.setItem('theme', 'dark');
        themeToggle.innerHTML = '<i class="fas fa-sun"></i>';
    }
}

// Form elements
const todoForm = document.getElementById('todoForm');
const todoInput = document.getElementById('todoInput');
const descriptionInput = document.getElementById('descriptionInput');
const prioritySelect = document.getElementById('prioritySelect');
const categorySelect = document.getElementById('categorySelect');
const dueDateInput = document.getElementById('dueDateInput');
const reminderInput = document.getElementById('reminderInput');
const tagsInput = document.getElementById('tagsInput');
const recurringSelect = document.getElementById('recurringSelect');
const formExtra = document.getElementById('formExtra');

// Initialize drag and drop
const todoList = document.getElementById('todoList');
new Sortable(todoList, {
    animation: 150,
    handle: '.drag-handle',
    ghostClass: 'dragging',
    onEnd: function(evt) {
        const todoIds = Array.from(todoList.children).map(item => item.dataset.id);
        updateTodoOrder(todoIds);
    }
});

// Toggle form extra options
function toggleFormExtra() {
    const isVisible = formExtra.style.display === 'block';
    formExtra.style.display = isVisible ? 'none' : 'block';
    document.querySelector('.toggle-extra i').className = isVisible ? 'fas fa-chevron-down' : 'fas fa-chevron-up';
}

// Subtask management
let subtaskInputs = [];

function addSubtaskInput() {
    const subtasksList = document.getElementById('subtasksList');
    const subtaskDiv = document.createElement('div');
    subtaskDiv.className = 'subtask-input';
    subtaskDiv.innerHTML = `
        <input type="text" placeholder="Subtask..." class="subtask-field">
        <button type="button" onclick="removeSubtaskInput(this)" class="remove-subtask">×</button>
    `;
    subtasksList.appendChild(subtaskDiv);
}

function removeSubtaskInput(button) {
    button.parentElement.remove();
}

// Add todo
todoForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const subtasks = Array.from(document.querySelectorAll('.subtask-field'))
        .map(input => input.value.trim())
        .filter(value => value);
    
    const tags = tagsInput.value.split(',').map(tag => tag.trim()).filter(tag => tag);
    
    const data = {
        content: todoInput.value.trim(),
        description: descriptionInput.value.trim(),
        priority: prioritySelect.value,
        category: categorySelect.value,
        due_date: dueDateInput.value,
        reminder: reminderInput.value,
        tags: tags,
        recurring: recurringSelect.value,
        subtasks: subtasks
    };
    
    try {
        const response = await fetch('/add', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            location.reload();
        }
    } catch (error) {
        console.error('Error adding todo:', error);
    }
});

// Search functionality
const searchInput = document.getElementById('searchInput');
const categoryFilter = document.getElementById('categoryFilter');
const priorityFilter = document.getElementById('priorityFilter');
let searchTimeout;

searchInput.addEventListener('input', () => {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(performSearch, 300);
});

categoryFilter.addEventListener('change', performSearch);
priorityFilter.addEventListener('change', performSearch);

async function performSearch() {
    const params = new URLSearchParams({
        q: searchInput.value,
        category: categoryFilter.value,
        priority: priorityFilter.value
    });
    
    try {
        const response = await fetch(`/search?${params}`);
        const result = await response.json();
        
        // Update todo list with search results
        updateTodoList(result.todos);
    } catch (error) {
        console.error('Error searching:', error);
    }
}

function updateTodoList(todos) {
    // This is a simplified version - you'd need to recreate the full HTML structure
    const todoList = document.getElementById('todoList');
    if (todos.length === 0) {
        todoList.innerHTML = '';
        document.getElementById('emptyState').style.display = 'block';
    } else {
        // Re-render todos based on search results
        location.reload(); // For simplicity, just reload
    }
}

// Toggle todo
async function toggleTodo(id) {
    try {
        const response = await fetch(`/toggle/${id}`, {
            method: 'PUT'
        });
        
        const result = await response.json();
        
        if (result.success) {
            const todoItem = document.querySelector(`[data-id="${id}"]`);
            todoItem.classList.toggle('completed');
            updateStats();
        }
    } catch (error) {
        console.error('Error toggling todo:', error);
    }
}

// Toggle subtask
async function toggleSubtask(id) {
    try {
        const response = await fetch(`/subtask/toggle/${id}`, {
            method: 'PUT'
        });
        
        const result = await response.json();
        
        if (result.success) {
            location.reload();
        }
    } catch (error) {
        console.error('Error toggling subtask:', error);
    }
}

// Delete todo
async function deleteTodo(id) {
    if (confirm('Are you sure you want to delete this task?')) {
        try {
            const response = await fetch(`/delete/${id}`, {
                method: 'DELETE'
            });
            
            const result = await response.json();
            
            if (result.success) {
                const todoItem = document.querySelector(`[data-id="${id}"]`);
                todoItem.style.animation = 'slideOut 0.3s ease-out';
                setTimeout(() => {
                    todoItem.remove();
                    updateStats();
                }, 300);
            }
        } catch (error) {
            console.error('Error deleting todo:', error);
        }
    }
}

// Archive todo
async function archiveTodo(id) {
    try {
        const response = await fetch(`/archive/${id}`, {
            method: 'PUT'
        });
        
        const result = await response.json();
        
        if (result.success) {
            const todoItem = document.querySelector(`[data-id="${id}"]`);
            todoItem.style.animation = 'fadeOut 0.3s ease-out';
            setTimeout(() => {
                todoItem.remove();
                updateStats();
            }, 300);
        }
    } catch (error) {
        console.error('Error archiving todo:', error);
    }
}

// Edit todo
const editModal = document.getElementById('editModal');
const editForm = document.getElementById('editForm');
const editId = document.getElementById('editId');
const editInput = document.getElementById('editInput');
const editDescription = document.getElementById('editDescription');
const editPriority = document.getElementById('editPriority');
const editCategory = document.getElementById('editCategory');
const editDueDate = document.getElementById('editDueDate');
const editReminder = document.getElementById('editReminder');
const editTags = document.getElementById('editTags');

function editTodo(id) {
    const todoItem = document.querySelector(`[data-id="${id}"]`);
    const todoText = todoItem.querySelector('.todo-text').textContent;
    const todoDesc = todoItem.querySelector('.todo-description');
    const priority = todoItem.getAttribute('data-priority');
    const category = todoItem.getAttribute('data-category');
    const tags = Array.from(todoItem.querySelectorAll('.tag')).map(tag => tag.textContent.replace('#', ''));
    
    editId.value = id;
    editInput.value = todoText;
    editDescription.value = todoDesc ? todoDesc.textContent : '';
    editPriority.value = priority;
    editCategory.value = category || '';
    editTags.value = tags.join(', ');
    
    // Handle dates
    const dueDateElement = todoItem.querySelector('.due-date');
    if (dueDateElement) {
        const dateText = dueDateElement.textContent.trim();
        const dateMatch = dateText.match(/\d{4}-\d{2}-\d{2}/);
        if (dateMatch) {
            editDueDate.value = dateMatch[0];
        }
    }
    
    editModal.classList.add('active');
}

function closeEditModal() {
    editModal.classList.remove('active');
    editForm.reset();
}

editForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const id = editId.value;
    const tags = editTags.value.split(',').map(tag => tag.trim()).filter(tag => tag);
    
    const data = {
        content: editInput.value.trim(),
        description: editDescription.value.trim(),
        priority: editPriority.value,
        category: editCategory.value,
        due_date: editDueDate.value,
        reminder: editReminder.value,
        tags: tags
    };
    
    try {
        const response = await fetch(`/update/${id}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            location.reload();
        }
    } catch (error) {
        console.error('Error updating todo:', error);
    }
});

// Timer functionality
let timerInterval;
let timerSeconds = 0;
let currentTimerTodoId = null;

function startTimer(todoId) {
    currentTimerTodoId = todoId;
    timerSeconds = 0;
    document.getElementById('timerModal').classList.add('active');
    
    timerInterval = setInterval(() => {
        timerSeconds++;
        updateTimerDisplay();
    }, 1000);
}

function updateTimerDisplay() {
    const hours = Math.floor(timerSeconds / 3600);
    const minutes = Math.floor((timerSeconds % 3600) / 60);
    const seconds = timerSeconds % 60;
    
    document.getElementById('timerDisplay').textContent = 
        `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
}

function pauseTimer() {
    clearInterval(timerInterval);
}

async function stopTimer() {
    clearInterval(timerInterval);
    
    if (currentTimerTodoId) {
        const minutes = Math.floor(timerSeconds / 60);
        
        try {
            await fetch(`/update/${currentTimerTodoId}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    time_spent: minutes
                })
            });
        } catch (error) {
            console.error('Error updating time:', error);
        }
    }
    
    document.getElementById('timerModal').classList.remove('active');
    timerSeconds = 0;
    currentTimerTodoId = null;
}

// Update todo order
async function updateTodoOrder(todoIds) {
    try {
        await fetch('/reorder', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ todo_ids: todoIds })
        });
    } catch (error) {
        console.error('Error updating order:', error);
    }
}

// Export functionality
function exportTodos(format) {
    window.location.href = `/export/${format}`;
}

// Clear completed
async function clearCompleted() {
    if (confirm('Are you sure you want to archive all completed tasks?')) {
        const completedTodos = document.querySelectorAll('.todo-item.completed');
        
        for (const todo of completedTodos) {
            await archiveTodo(todo.dataset.id);
        }
    }
}

// Statistics
async function openStats() {
    try {
        const response = await fetch('/stats');
        const stats = await response.json();
        
        document.getElementById('statsModal').classList.add('active');
        
        // Create charts
        createWeekChart(stats);
        createCategoryChart(stats);
        createPriorityChart(stats);
        createCompletionChart(stats);
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

function createWeekChart(stats) {
    const ctx = document.getElementById('weekChart').getContext('2d');
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
            datasets: [{
                label: 'Tasks Completed',
                data: [12, 19, 3, 5, 2, 3, 9], // This would come from actual data
                borderColor: 'rgb(59, 130, 246)',
                tension: 0.1
            }]
        }
    });
}

function createCategoryChart(stats) {
    const ctx = document.getElementById('categoryChart').getContext('2d');
    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(stats.by_category),
            datasets: [{
                data: Object.values(stats.by_category),
                backgroundColor: [
                    'rgb(59, 130, 246)',
                    'rgb(16, 185, 129)',
                    'rgb(245, 158, 11)',
                    'rgb(239, 68, 68)',
                    'rgb(139, 92, 246)'
                ]
            }]
        }
    });
}

function createPriorityChart(stats) {
    // Similar implementation
}

function createCompletionChart(stats) {
    const ctx = document.getElementById('completionChart').getContext('2d');
    new Chart(ctx, {
        type: 'pie',
        data: {
            labels: ['Completed', 'Active'],
            datasets: [{
                data: [stats.completed, stats.active],
                backgroundColor: ['rgb(16, 185, 129)', 'rgb(245, 158, 11)']
            }]
        }
    });
}

function closeStatsModal() {
    document.getElementById('statsModal').classList.remove('active');
}

// Archive functionality
async function openArchive() {
    try {
        const response = await fetch('/archives');
        const result = await response.json();
        
        const archiveList = document.getElementById('archiveList');
        archiveList.innerHTML = '';
        
        if (result.todos.length === 0) {
            archiveList.innerHTML = '<p class="empty-message">No archived tasks</p>';
        } else {
            result.todos.forEach(todo => {
                const item = document.createElement('div');
                item.className = 'archive-item';
                item.innerHTML = `
                    <div>
                        <strong>${todo.content}</strong>
                        <small>Completed: ${todo.date_completed}</small>
                    </div>
                    <button class="restore-btn" onclick="restoreTodo(${todo.id})">
                        <i class="fas fa-undo"></i> Restore
                    </button>
                `;
                archiveList.appendChild(item);
            });
        }
        
        document.getElementById('archiveModal').classList.add('active');
    } catch (error) {
        console.error('Error loading archives:', error);
    }
}

async function restoreTodo(id) {
    // Implementation for restoring archived todos
    location.reload();
}

function closeArchiveModal() {
    document.getElementById('archiveModal').classList.remove('active');
}

// Shortcuts
function openShortcuts() {
    document.getElementById('shortcutsModal').classList.add('active');
}

function closeShortcutsModal() {
    document.getElementById('shortcutsModal').classList.remove('active');
}

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey) {
        switch(e.key) {
            case 'n':
                e.preventDefault();
                todoInput.focus();
                break;
            case 'f':
                e.preventDefault();
                searchInput.focus();
                break;
            case 's':
                e.preventDefault();
                toggleTheme();
                break;
            case 'e':
                e.preventDefault();
                exportTodos('json');
                break;
        }
    }
    
    if (e.key === 'Escape') {
        // Close any open modal
        document.querySelectorAll('.modal.active').forEach(modal => {
            modal.classList.remove('active');
        });
    }
});

// Filter functionality
const filterButtons = document.querySelectorAll('.filter-btn');

filterButtons.forEach(btn => {
    btn.addEventListener('click', () => {
        const filter = btn.getAttribute('data-filter');
        
        filterButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        
        const todos = document.querySelectorAll('.todo-item');
        const today = new Date().toISOString().split('T')[0];
        
        todos.forEach(todo => {
            const isCompleted = todo.classList.contains('completed');
            const dueDate = todo.querySelector('.due-date')?.textContent.match(/\d{4}-\d{2}-\d{2}/)?.[0];
            const isOverdue = dueDate && dueDate < today && !isCompleted;
            const isToday = dueDate === today;
            
            switch(filter) {
                case 'all':
                    todo.style.display = 'flex';
                    break;
                case 'active':
                    todo.style.display = isCompleted ? 'none' : 'flex';
                    break;
                case 'completed':
                    todo.style.display = isCompleted ? 'flex' : 'none';
                    break;
                case 'today':
                    todo.style.display = isToday ? 'flex' : 'none';
                    break;
                case 'overdue':
                    todo.style.display = isOverdue ? 'flex' : 'none';
                    break;
            }
        });
    });
});

// Stats update
function updateStats() {
    const todos = document.querySelectorAll('.todo-item');
    const completed = document.querySelectorAll('.todo-item.completed');
    const active = todos.length - completed.length;
    const today = new Date().toISOString().split('T')[0];
    const overdue = document.querySelectorAll('.todo-item:not(.completed) .due-date').length;
    
    document.getElementById('totalTasks').textContent = todos.length;
    document.getElementById('activeTasks').textContent = active;
    document.getElementById('completedTasks').textContent = completed.length;
    document.getElementById('overdueTasks').textContent = overdue;
    
    document.getElementById('emptyState').style.display = todos.length === 0 ? 'block' : 'none';
}

// Close modals on outside click
document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
        }
    });
});

// Add animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideOut {
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
    
    @keyframes fadeOut {
        to {
            opacity: 0;
            transform: scale(0.9);
        }
    }
`;
document.head.appendChild(style);

// Initialize
updateStats();

// Auto-save draft
let draftTimeout;
todoInput.addEventListener('input', () => {
    clearTimeout(draftTimeout);
    draftTimeout = setTimeout(() => {
        localStorage.setItem('todoDraft', todoInput.value);
    }, 1000);
});

// Restore draft on load
const draft = localStorage.getItem('todoDraft');
if (draft) {
    todoInput.value = draft;
}

// Clear draft on submit
todoForm.addEventListener('submit', () => {
    localStorage.removeItem('todoDraft');
});

// Check for reminders every minute
setInterval(() => {
    checkReminders();
}, 60000);

async function checkReminders() {
    // In a real app, this would check for due reminders and show notifications
    if ('Notification' in window && Notification.permission === 'granted') {
        // Check todos with reminders
    }
}

// Request notification permission
if ('Notification' in window && Notification.permission === 'default') {
    Notification.requestPermission();
}
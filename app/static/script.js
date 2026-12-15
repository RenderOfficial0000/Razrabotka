document.addEventListener('DOMContentLoaded', () => {
    const lists = {
        'todo': document.getElementById('todo-list'),
        'in_progress': document.getElementById('in_progress-list'),
        'done': document.getElementById('done-list')
    };

    const counts = {
        'todo': document.getElementById('count-todo'),
        'in_progress': document.getElementById('count-in_progress'),
        'done': document.getElementById('count-done')
    };

    const tokenMeta = document.querySelector('meta[name="jwt-token"]');
    const jwtToken = tokenMeta ? tokenMeta.content : null;

    function authHeaders() {
        const headers = { 'Content-Type': 'application/json' };
        if (jwtToken) headers['Authorization'] = `Bearer ${jwtToken}`;
        return headers;
    }

    async function loadTasks() {
        try {
            const response = await fetch('/api/tasks?per_page=100', {
                headers: authHeaders()
            });
            if (!response.ok) throw new Error('Ошибка загрузки задач');
            const data = await response.json();

            Object.values(lists).forEach(list => list.innerHTML = '');

            data.tasks.forEach(task => {
                const card = createTaskCard(task);
                const status = task.status || 'todo';
                if (lists[status]) lists[status].appendChild(card);
            });

            updateCounts();
        } catch (error) {
            console.error('Ошибка:', error);
        }
    }

    function createTaskCard(task) {
        const card = document.createElement('div');
        card.className = 'task-card' + (task.is_completed ? ' completed' : '');
        card.draggable = true;
        card.dataset.taskId = task.id;
        card.dataset.status = task.status;

        card.innerHTML = `
            <h3>${escapeHtml(task.title)}</h3>
            <p>${escapeHtml(task.description || '')}</p>
            <span class="badge priority-${task.priority}">${task.priority}</span>
        `;

        card.addEventListener('dragstart', () => card.classList.add('dragging'));
        card.addEventListener('dragend', () => card.classList.remove('dragging'));
        return card;
    }

    function updateCounts() {
        for (const status in lists) {
            if (counts[status]) counts[status].textContent = lists[status].children.length;
        }
    }

    Object.entries(lists).forEach(([status, list]) => {
        list.addEventListener('dragover', (e) => {
            e.preventDefault();
            const dragging = document.querySelector('.dragging');
            if (dragging && dragging.parentElement !== list) list.appendChild(dragging);
        });

        list.addEventListener('drop', async (e) => {
            e.preventDefault();
            const dragging = document.querySelector('.dragging');
            if (!dragging) return;

            const taskId = dragging.dataset.taskId;
            const oldStatus = dragging.dataset.status;
            const newStatus = status;
            if (oldStatus === newStatus) return;

            dragging.dataset.status = newStatus;
            updateCounts();

            try {
                const response = await fetch(`/api/tasks/${taskId}`, {
                    method: 'PUT',
                    headers: authHeaders(),
                    body: JSON.stringify({ status: newStatus })
                });
                if (!response.ok) throw new Error('Ошибка сервера');

                if (newStatus === 'done') dragging.classList.add('completed');
                else dragging.classList.remove('completed');
            } catch (error) {
                console.error('Не удалось сохранить статус:', error);
                const oldList = lists[oldStatus];
                if (oldList) {
                    oldList.appendChild(dragging);
                    dragging.dataset.status = oldStatus;
                    updateCounts();
                }
                alert('Ошибка сохранения. Карточка возвращена на место.');
            }
        });
    });

    const aiBtn = document.getElementById('ai-advice-btn');
    const aiModal = document.getElementById('ai-modal');
    const aiText = document.getElementById('ai-advice-text');
    const aiClose = document.getElementById('ai-modal-close');

    if (aiBtn) {
        aiBtn.addEventListener('click', async () => {
            aiModal.style.display = 'flex';
            aiText.textContent = 'Анализирую задачи...';

            try {
                const response = await fetch('/api/ai/advice', {
                    headers: authHeaders()
                });
                const data = await response.json();
                aiText.textContent = data.advice || 'Не удалось получить совет';
            } catch (err) {
                aiText.textContent = 'Ошибка при обращении к ИИ';
            }
        });
    }

    if (aiClose) {
        aiClose.addEventListener('click', () => {
            aiModal.style.display = 'none';
        });
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    loadTasks();
});
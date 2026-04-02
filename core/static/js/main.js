// main.js - AJAX interactions with toast notifications

document.addEventListener('DOMContentLoaded', function() {
    // Helper function to show toast notifications
    function showToast(message, type = 'success') {
        const toastEl = document.getElementById('liveToast');
        const toastBody = toastEl.querySelector('.toast-body');
        const toastHeader = toastEl.querySelector('.toast-header');
        
        // Update toast styling based on type
        toastEl.classList.remove('bg-success', 'bg-danger', 'bg-warning');
        if (type === 'success') {
            toastEl.classList.add('bg-success', 'text-white');
            toastHeader.style.backgroundColor = 'rgba(40, 167, 69, 0.9)';
        } else if (type === 'error') {
            toastEl.classList.add('bg-danger', 'text-white');
            toastHeader.style.backgroundColor = 'rgba(220, 53, 69, 0.9)';
        } else if (type === 'info') {
            toastEl.classList.add('bg-info', 'text-white');
            toastHeader.style.backgroundColor = 'rgba(23, 162, 184, 0.9)';
        }
        
        toastBody.textContent = message;
        const toast = new bootstrap.Toast(toastEl);
        toast.show();
    }

    // Handle task status update form
    const taskUpdateForm = document.getElementById('task-update-form');
    if (taskUpdateForm) {
        taskUpdateForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const taskId = this.dataset.taskId;
            const status = document.getElementById('status').value;
            const comment = document.getElementById('comment').value;
            const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]').value;

            fetch(`/task/${taskId}/update/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrftoken
                },
                body: JSON.stringify({ status: status, comment: comment })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showToast('Task status updated successfully!', 'success');
                    // Optionally update the status badge dynamically instead of reload
                    // For simplicity, reload the page to reflect changes
                    setTimeout(() => location.reload(), 1500);
                } else {
                    showToast('Error updating task: ' + (data.error || 'Unknown error'), 'error');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                showToast('Network error. Please try again.', 'error');
            });
        });
    }

    // Handle complete training buttons
    const completeButtons = document.querySelectorAll('.complete-training');
    completeButtons.forEach(button => {
        button.addEventListener('click', function() {
            const moduleId = this.dataset.id;
            const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;

            fetch(`/training/${moduleId}/complete/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrftoken,
                    'Content-Type': 'application/json'
                }
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Replace button with completed badge
                    const badge = document.createElement('span');
                    badge.className = 'badge bg-success';
                    badge.innerHTML = '<i class="fas fa-check me-1"></i>Completed';
                    this.parentNode.replaceChild(badge, this);
                    showToast('Training marked as complete!', 'success');
                } else {
                    showToast('Error: ' + (data.error || 'Could not mark as complete.'), 'error');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                showToast('Network error. Please try again.', 'error');
            });
        });
    });

    // Auto-refresh notifications count (optional polling)
    // Uncomment the lines below after creating the endpoint
    /*
    async function updateNotificationCount() {
        try {
            const response = await fetch('/notifications/unread-count/');
            const data = await response.json();
            const badge = document.querySelector('.navbar .badge');
            if (badge) {
                if (data.count > 0) {
                    badge.textContent = data.count;
                    badge.style.display = 'inline';
                } else {
                    badge.style.display = 'none';
                }
            }
        } catch (error) {
            console.error('Failed to update notification count:', error);
        }
    }
    // Poll every 30 seconds
    setInterval(updateNotificationCount, 30000);
    */
});
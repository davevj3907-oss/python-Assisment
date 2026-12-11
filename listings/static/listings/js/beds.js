function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === name + '=') {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

document.addEventListener('DOMContentLoaded', function () {
    const msgEl = document.getElementById('msg');
    let hideTimer = null;

    function showMessage(text, isSuccess) {
        if (!msgEl) {
            return;
        }
        if (hideTimer) {
            clearTimeout(hideTimer);
        }
        msgEl.textContent = text;
        msgEl.className = isSuccess ? 'msg-success' : 'msg-error';
        hideTimer = setTimeout(function () {
            msgEl.className = '';
            msgEl.textContent = '';
        }, 3000);
    }

    const buttons = document.querySelectorAll('.update-beds-btn');
    buttons.forEach(function (btn) {
        btn.addEventListener('click', function () {
            const pgId = btn.dataset.pgId;
            const url = btn.dataset.url;
            const input = document.getElementById('beds-input-' + pgId);
            const cell = document.getElementById('beds-cell-' + pgId);
            const bedsValue = Number(input.value);

            fetch(url, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('stayfinder_csrftoken') || getCookie('csrftoken')
                },
                body: JSON.stringify({ available_beds: bedsValue })
            })
                .then(function (response) {
                    return response.json().then(function (data) {
                        return { ok: response.ok, data: data };
                    });
                })
                .then(function (result) {
                    if (result.ok) {
                        if (cell) {
                            cell.textContent = result.data.available_beds;
                        }
                        showMessage(result.data.message || 'Beds updated.', true);
                    } else {
                        showMessage(result.data.error || 'Failed to update beds.', false);
                    }
                })
                .catch(function () {
                    showMessage('Network error while updating beds.', false);
                });
        });
    });
});

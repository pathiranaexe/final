
// Dark modes added with co pilot
document.addEventListener('DOMContentLoaded', function () {
    // Fade in on page load
    document.body.style.opacity = 0;
    document.body.style.transition = 'opacity 0.7s';
    setTimeout(function () {
        document.body.style.opacity = 1;
        if (localStorage.getItem('darkMode') === 'enabled') {
            enableDarkMode();
        }
    }, 50);

    function enableDarkMode() {
        document.body.classList.add('bg-dark', 'text-light');
        document.body.style.backgroundImage = "url('{{ url_for('static', filename='bg dark.PNG') }}')";
        document.body.style.backgroundSize = "cover";
        document.body.style.backgroundRepeat = "no-repeat";
        document.body.style.backgroundPosition = "center";
        document.querySelector('footer').classList.add('bg-dark', 'text-light');
        document.getElementById('darkModeBtn').classList.remove('bg-dark', 'text-light', 'btn-outline-dark', 'btn-outline-success');
        document.getElementById('darkModeBtn').classList.add('btn', 'btn-outline-light');
        localStorage.setItem('darkMode', 'enabled');
    }

    function disableDarkMode() {
        document.body.classList.remove('bg-dark', 'text-light');
        document.body.style.backgroundImage = '';
        document.querySelector('footer').classList.remove('bg-dark', 'text-light');
        const btn = document.getElementById('darkModeBtn');
        btn.className = 'btn btn-outline-dark';
        localStorage.setItem('darkMode', 'disabled');
    }

    document.getElementById('darkModeBtn').onclick = function () {
        if (document.body.classList.contains('bg-dark')) {
            disableDarkMode();
        } else {
            enableDarkMode();
        }
    };

    // Fade out on link click added with copilot
    document.querySelectorAll('a').forEach(function (link) {
        // Only fade for internal links
        link.addEventListener('click', function (e) {
            const href = link.getAttribute('href');
            if (
                href &&
                !href.startsWith('http') &&
                !href.startsWith('#') &&
                !link.hasAttribute('target')
            ) {
                e.preventDefault();
                document.body.style.opacity = 0;
                setTimeout(function () {
                    window.location = href;
                }, 500);
            }
        });
    });
});

function updateItem(checkbox) {
    const itemId = checkbox.dataset.id;
    const isCompleted = checkbox.checked;
    checkbox.disabled = true;  // Prevent multiple clicks

    fetch('/check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: itemId, completed: isCompleted })
    })
        .then(response => {
            if (!response.ok) {
                checkbox.checked = !isCompleted;
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(data => {
            if (data.status !== 'success') {
                checkbox.checked = !isCompleted;
                throw new Error('Server reported error');
            }
            console.log('Update successful:', data);
        })
        .catch(error => {
            console.error('Update failed:', error);
            alert('Failed to update: ' + error.message);
        })
        .finally(() => {
            checkbox.disabled = false;
        });
}

window.addEventListener('popstate', function (event) {
    history.pushState(null, document.title, location.href);
});
history.pushState(null, document.title, location.href);
const sign_in_btn = document.querySelector("#sign-in-btn");
const sign_up_btn = document.querySelector("#sign-up-btn");
const container = document.querySelector(".container");

sign_up_btn.addEventListener("click", () => {
  container.classList.add("sign-up-mode");
});

sign_in_btn.addEventListener("click", () => {
  container.classList.remove("sign-up-mode");
});




document.querySelector('.sign-in-form').addEventListener('submit', function(e) {
    e.preventDefault();
    fetch('/login', {
        method: 'POST',
        body: new FormData(this)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = '/chat';  // Redirection vers le chat
        } else {
            alert(data.message || 'Login failed');
        }
    });
});

document.querySelector('.sign-up-form').addEventListener('submit', function(e) {
    e.preventDefault();
    fetch('/register', {
        method: 'POST',
        body: new FormData(this)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Afficher le message de succès et rediriger vers login
            alert(data.message || 'Registration successful! Please log in.');
            window.location.href = data.redirect;
        } else {
            alert(data.message || 'Registration failed');
        }
    });
});
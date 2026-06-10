// =========================================================================
// MODIFY HEADER ACCORDING TO WETHER USER IS LOGGED IN OR NOT ON LEADERBOARD
// =========================================================================

async function getCurrentUser() {
    const response = await fetch('/api/me');
    if(response.ok) {
        const userData = await response.json();
        if(userData.logged_in) return userData.username;
        else return null;
    }
}

async function checkCurrentUser() {
    const loginBtn = document.getElementById("loginBtn");
    const logoutBtn = document.getElementById("logoutBtn");
    const user = document.getElementById("name");

    const userName = await getCurrentUser();
    if(userName) {
        loginBtn.style.display = "None";
        logoutBtn.style.display = "Block";
        user.style.display = "Block";
        user.innerText = userName;
    }
    else {
        loginBtn.style.display = "Block";
        logoutBtn.style.display = "None";
        user.style.display = "None";
    }
}

// ========================================================================
// FETCHING DATA FROM SQL DATABASE VIA BACKEND AND ADD TO LEADERBOARD TABLE
// ========================================================================

async function renderLeaderboard(users, tbody) {
    tbody.innerHTML="";
    if(users.length == 0) {
        tbody.innerHTML = `<tr><td colspan="5">No users found in database</td></tr>`;
        return;
    }
    const cookie = await getCurrentUser();
    users.forEach(user => {
        const row = document.createElement("tr");

        const uid = document.createElement("td");
        uid.innerText = `${user.uid}`;
        row.append(uid);

        const parent = document.createElement("td");
        const name = document.createElement("strong");
        name.innerText = `${user.name}`;
        name.style.display = "flex";
        name.style.justifyContent = "center";
        name.style.alignItems = "center";
        parent.append(name);
        
        if(cookie != null && cookie === user.name) {
            const you = document.createElement("div");
            you.innerText = "YOU";
            you.classList.add("status-badge");
            you.classList.add("online");
            parent.append(you);
        }
        else {
            const blank = document.createElement("div");
            blank.innerText = "PLAYER";
            blank.classList.add("status-badge");
            blank.classList.add("offline");
            parent.append(blank);
        }
        parent.style.display = "flex";
        parent.style.flexDirection = "row";
        parent.style.gap = "30px";
        row.append(parent);

        const rating = document.createElement("td");
        rating.innerText = `🏆 ${user.elo_rating}`;
        row.append(rating);

        const status = document.createElement("td");
        status.innerHTML = `
            <span class="status-badge ${user.is_online ? 'online' : 'offline'}">
                ${user.is_online ? "● Online" : "○ Offline"}
            </span>
        `;
        row.append(status);

        const website = document.createElement("td");
        website.innerHTML = `<a href="https://${user.url}">Profile</a>`;
        row.append(website);

        tbody.append(row);
    });
}

async function loadData() {
    checkCurrentUser()
    const tbody = document.querySelector("#data-table-body");
    tbody.innerHTML = `<tr><td colspan="5">Loading players data from database...</td></tr>`;

    try {
        const socket = new WebSocket("wss://127.0.0.1:8000/ws")
        socket.addEventListener("message", (event) => {
            const msg = JSON.parse(event.data);
            if(msg.type === "update") renderLeaderboard(msg.data, tbody);
        });
    }
    catch(error) {
        console.error("Error fetching database: ", error);
        tbody.innerHTML = `
            <tr><td colspan="5" style="color: red; font-weight: bold; text-align: center;">
                Failed to load database records. Ensure your FastAPI server is running.
            </td></tr>
        `;
    }
}

window.addEventListener("DOMContentLoaded", loadData);

// ===================================================================================
// ON CLICKING LOGOUT UPDATE SQL DATABASE VIA BACKEND AND THEN REDIRECT TO LOGOUT PAGE
// ===================================================================================

document.getElementById("logoutBtn").addEventListener("click", async (e) => {
    e.preventDefault();

    try {
        const response = await fetch("/api/logout", {method: "POST"});
        if(response.ok) window.location.href = "/static/logout.html";
    }
    catch(error) {console.error(`Failed Logout: ${error}`);}
});
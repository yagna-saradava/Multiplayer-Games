// =========================================================================
// MODIFY HEADER ACCORDING TO WETHER USER IS LOGGED IN OR NOT ON LEADERBOARD
// =========================================================================
async function getCurrentUser() {
    const response = await fetch('/api/me');
    if(response.ok) {
        const userData = await response.json();
        // console.log(userData);
        if(userData.logged_in) return userData.username;
        else return null;
    }
}

async function userProfile() {
    const loginBtn = document.getElementById("loginBtn");
    const logoutBtn = document.getElementById("logoutBtn");
    const user = document.getElementById("name");

    const userName = await getCurrentUser();
    // console.log(userName);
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

        alert('Please Login to access the arena');
        window.location.href = '/static/login.html';
    }
}

// ===============================
// SEND OR RECIEVE CHALLANGE ALERT
// ===============================
const ws = new WebSocket("wss://127.0.0.1:8000/ws/challange");
ws.addEventListener('message', (event) => {
    const msg = JSON.parse(event.data);
    const msg_type = msg.type;
    if(msg_type === "receive_challange") {
        const question = msg.question;
        const options = msg.options;
        const challanger = msg.challanger;
        const answer = confirm(question);
        ws.send(JSON.stringify({
            "type": "send_answer",
            "targetUser": challanger,
            "answer": answer ? options[0] : options[1]
        }));
    }
    else if(msg_type === "receive_answers") {
        const chosenAns = msg.chosenAnswer;
        const answerer = msg.answerer;
        alert(`Challange ${chosenAns} by ${answerer}`);
    }
});
async function initiateDuel(targetUser) {
    const challanger = await getCurrentUser();
    console.debug('Challenge socket open — sending challenge to', targetUser);
    ws.send(JSON.stringify({
        "type": "send_challange",
        "targetUser": targetUser,
        "question": `${challanger} challanges you for a duel tic-tac-toe battle`,
        "options": ["Accept", "Decline"]
    }));
}

// ==========================================================================
// LOAD ARENA CARDS AND ADD FUNCTIONALITY TO CHALLANGE BUTTON USING WEBSOCKET
// ==========================================================================
async function renderArena(online, grid) {
    grid.innerHTML = "";
    if(online.length === 1) {   // 1 and not 0 because we have not removed the user itself yet
        grid.innerHTML = '<div class="empty-state">The Arena is quiet...<br>No combatants online.</div>';
        return;
    }

    const curUserName = await getCurrentUser();
    if(curUserName === null) {
        alert('Please Login to access the arena');
        window.location.href = '/static/login.html';
        return;
    }

    online.forEach(player => {
        if(curUserName!=player.name) {
            const oneCard = `
                <div class="arena-card">
                    <div class="card-meta">
                        <span class="rand-badge">UID #${player.uid}</span>
                        <span class="live-indicator">● LIVE</span>
                    </div>
                    <div class="card-identity">
                        <div class="player-avatar-large">${player.name[0]}</div>
                        <h3 class="player-title">${player.name}</h3>
                        <div class="player-rating">🏆 ${player.elo_rating} <span class="rating-label">ELO</span></div>
                    </div>
                    <div class="card-actions">
                        <a href="https://${player.url}" target="_blank" class="view-profile-link">Inspect Profile</a>
                        <button class="challenge-btn" onclick="initiateDuel('${player.name}')">Challenge</button>
                    </div>
                </div>
            `;
            grid.innerHTML += oneCard;
        }
    });
}

async function loadArenaCards() {
    userProfile()
    const grid = document.querySelector("#arena-grid");
    grid.innerHTML = `<div class="loading-state">Scanning database for active players...</div>`;

    const socket = new WebSocket("wss://127.0.0.1:8000/ws");
    console.debug('Opening arena socket to wss://127.0.0.1:8000/ws');
    socket.addEventListener("message", (event) => {
        try {
            const msg = JSON.parse(event.data);
            console.log(msg);
            const online = msg.data.filter(player => player.is_online === true)
            if(msg.type === "update") renderArena(online, grid);
        } catch(error) {
            console.error(`Arena Fetch Fault: ${error}`);
            grid.innerHTML = '<div class="error-state">Failed to map system data. Core connection offline.</div>';
        }
    });
}

window.addEventListener('load', loadArenaCards)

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
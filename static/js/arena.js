async function loadArenaCards() {
    const grid = document.querySelector("#arena-grid");
    grid.innerHTML = `<div class="loading-state">Scanning database for active players...</div>`;

    try {
        const response = await fetch("/api/users");
        if(!response.ok) throw Error(`Server status fault: ${response.status}`);

        const players = await response.json();
        grid.innerHTML = "";
        const online = players.filter(player => player.is_online === true)

        if(online.length === 0) {
            grid.innerHTML = '<div class="empty-state">The Arena is quiet...<br>No combatants online.</div>';
            return;
        }
        
        online.forEach(player => {
            const oneCard = `
                <div class="arena-card">
                    <div class="card-meta">
                        <span class="rand-badge">UID #${player.uid}</span>
                        <span class="live-indicator">● LIVE</span>
                    </div>
                    <div class="card-identity">
                        <div class="player-avatar-large"></div>
                        <h3 class="player-title">${player.name}</h3>
                        <div class="player-rating">🏆 ${player.elo_rating} <span class="rating-label">ELO</span></div>
                    </div>
                    <div class="card-actions">
                        <a href="https://${player.url}" target="_blank" class="view-profile-link">Inspect Profile</a>
                        <button class="challenge-btn" onclick="initiateDuel(${player.uid})">Challenge</button>
                    </div>
                </div>
            `;
            grid.innerHTML += oneCard;
        });
    }
    catch(error) {
        console.error(`Arena Fetch Fault: {error}`);
        grid.innerHTML = '<div class="error-state">Failed to map system data. Core connection offline.</div>';
    }
}

function initiateDuel(playerUid) {
    alert(`Initializing high-speed duel protocols with Combatant Target #${playerUid}...`);
}

window.addEventListener('DOMContentLoaded', loadArenaCards)
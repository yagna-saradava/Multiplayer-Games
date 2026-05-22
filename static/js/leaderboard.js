async function loadData() {
    const tbody = document.querySelector("#data-table-body");
    tbody.innerHTML = `<tr><td colspan="5">Loading players data from database...</td></tr>`;

    try {
        const response = await fetch("/api/users");
        if(!response.ok) throw new Error(`Server responded with return code: ${response.status}`);

        const users = await response.json()

        tbody.innerHTML="";

        if(users.length == 0) {
            tbody.innerHTML = `<tr><td colspan="5">No users found in database</td></tr>`;
            return;
        }
        users.forEach(user => {
            const row = document.createElement("tr");

            const uid = document.createElement("td");
            uid.innerText = `${user.uid}`;
            row.append(uid);

            const name = document.createElement("td");
            name.innerHTML = `<strong>${user.name}</strong>`;
            row.append(name);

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
            website.innerHTML = `<a href="${user.url}">Profile Link</a>`;
            row.append(website);

            tbody.append(row);
        });
    }
    catch(error) {
        console.error("Error fetching database: ", error);
        tableBody.innerHTML = `
            <tr><td colspan="5" style="color: red; font-weight: bold; text-align: center;">
                Failed to load database records. Ensure your FastAPI server is running.
            </td></tr>
        `;
    }
}

window.addEventListener("DOMContentLoaded", loadData);
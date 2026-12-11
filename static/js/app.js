
console.log("INFRA SIGHT AI initialized.");

// Display current date
function displayDate() {
    const dateElement = document.getElementById("current-date");

    const today = new Date();

    dateElement.textContent = today.toLocaleDateString("en-IN", {
        day: "2-digit",
        month: "short",
        year: "numeric"
    });
}


// Check Flask backend connection
async function checkSystem() {

    const statusElement = document.getElementById("system-status");

    try {

        const response = await fetch("/health");

        if (!response.ok) {
            throw new Error("Backend returned an error.");
        }

        const data = await response.json();

        statusElement.textContent =
            data.project + " : " + data.status.toUpperCase();

        console.log("Backend connected:", data);

    } catch (error) {

        statusElement.textContent = "Backend connection failed";

        console.error("Connection error:", error);

    }
}


// Highlight selected navigation link
function setupNavigation() {

    const navigationLinks = document.querySelectorAll(".nav-link");

    navigationLinks.forEach(function(link) {

        link.addEventListener("click", function() {

            navigationLinks.forEach(function(item) {
                item.classList.remove("active");
            });

            link.classList.add("active");

        });

    });

}


// Initialize dashboard
displayDate();
checkSystem();
setupNavigation();

console.log("Dashboard initialization completed.");

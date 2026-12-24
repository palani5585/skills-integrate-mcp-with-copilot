document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const messageDiv = document.getElementById("message");
  const signupContainer = document.getElementById("signup-container");
  const loginForm = document.getElementById("login-form");
  const userSession = document.getElementById("user-session");
  const userStatus = document.getElementById("user-status");
  const logoutButton = document.getElementById("logout-button");
  const authMessage = document.getElementById("auth-message");
  let csrfToken = null;

  function showAuthMessage(message, isError = false) {
    authMessage.textContent = message;
    authMessage.className = `message ${isError ? "error" : "success"}`;
  }

  function updateAuthUI(username, role) {
    const isStaff = role === "administrator" || role === "teacher";
    loginForm.classList.toggle("hidden", Boolean(username));
    userSession.classList.toggle("hidden", !username);
    signupContainer.classList.toggle("hidden", !isStaff);
    if (username) {
      userStatus.textContent = `Signed in as ${username} (${role})`;
    }
  }

  // Function to fetch activities from API
  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();

      // Clear loading message
      activitiesList.innerHTML = "";
      activitySelect.innerHTML =
        '<option value="">-- Select an activity --</option>';

      // Populate activities list
      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const participantCount =
          details.participant_count ?? details.participants.length;
        const spotsLeft = details.max_participants - participantCount;

        const participantsHTML = Array.isArray(details.participants)
          ? (details.participants.length > 0
            ? `<div class="participants-section">
              <h5>Participants:</h5>
              <ul class="participants-list">
                ${details.participants
                  .map(
                    (email) =>
                      `<li><span class="participant-email">${email}</span><button class="delete-btn" data-activity="${name}" data-email="${email}">❌</button></li>`
                  )
                  .join("")}
              </ul>
            </div>`
            : `<p><em>No participants yet</em></p>`)
          : `<p><em>Sign in as staff to view participants</em></p>`;

        activityCard.innerHTML = `
          <h4>${name}</h4>
          <p>${details.description}</p>
          <p><strong>Schedule:</strong> ${details.schedule}</p>
          <p><strong>Availability:</strong> ${spotsLeft} spots left</p>
          <div class="participants-container">
            ${participantsHTML}
          </div>
        `;

        activitiesList.appendChild(activityCard);

        // Add option to select dropdown
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        activitySelect.appendChild(option);
      });

      // Add event listeners to delete buttons
      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", handleUnregister);
      });
    } catch (error) {
      activitiesList.innerHTML =
        "<p>Failed to load activities. Please try again later.</p>";
      console.error("Error fetching activities:", error);
    }
  }

  // Handle unregister functionality
  async function handleUnregister(event) {
    const button = event.target;
    const activity = button.getAttribute("data-activity");
    const email = button.getAttribute("data-email");

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/unregister?email=${encodeURIComponent(email)}`,
        {
          method: "DELETE",
          headers: { "X-CSRF-Token": csrfToken },
        }
      );

      const result = await response.json();

      if (response.ok) {
        messageDiv.textContent = result.message;
        messageDiv.className = "success";

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        messageDiv.textContent = result.detail || "An error occurred";
        messageDiv.className = "error";
      }

      messageDiv.classList.remove("hidden");

      // Hide message after 5 seconds
      setTimeout(() => {
        messageDiv.classList.add("hidden");
      }, 5000);
    } catch (error) {
      messageDiv.textContent = "Failed to unregister. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error unregistering:", error);
    }
  }

  async function restoreSession() {
    const response = await fetch("/auth/me");
    if (response.status === 401) {
      csrfToken = null;
      updateAuthUI(null, null);
      return;
    }
    if (!response.ok) {
      throw new Error("Unable to check the current session");
    }

    const user = await response.json();
    csrfToken = user.csrf_token;
    updateAuthUI(user.username, user.role);
  }

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(loginForm);
    try {
      const response = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: formData.get("username"),
          password: formData.get("password"),
        }),
      });
      const result = await response.json();
      if (!response.ok) {
        showAuthMessage(result.detail || "Unable to log in", true);
        return;
      }

      csrfToken = result.csrf_token;
      updateAuthUI(result.username, result.role);
      loginForm.reset();
      showAuthMessage(`Signed in as ${result.username}`);
      await fetchActivities();
    } catch (error) {
      showAuthMessage("Unable to log in. Please try again.", true);
      console.error("Error logging in:", error);
    }
  });

  logoutButton.addEventListener("click", async () => {
    try {
      const response = await fetch("/auth/logout", {
        method: "POST",
        headers: { "X-CSRF-Token": csrfToken },
      });
      const result = await response.json();
      if (!response.ok) {
        showAuthMessage(result.detail || "Unable to log out", true);
        return;
      }

      csrfToken = null;
      updateAuthUI(null, null);
      showAuthMessage(result.message);
      await fetchActivities();
    } catch (error) {
      showAuthMessage("Unable to log out. Please try again.", true);
      console.error("Error logging out:", error);
    }
  });

  // Handle form submission
  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const activity = document.getElementById("activity").value;

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(
          activity
        )}/signup?email=${encodeURIComponent(email)}`,
        {
          method: "POST",
          headers: { "X-CSRF-Token": csrfToken },
        }
      );

      const result = await response.json();

      if (response.ok) {
        messageDiv.textContent = result.message;
        messageDiv.className = "success";
        signupForm.reset();

        // Refresh activities list to show updated participants
        fetchActivities();
      } else {
        messageDiv.textContent = result.detail || "An error occurred";
        messageDiv.className = "error";
      }

      messageDiv.classList.remove("hidden");

      // Hide message after 5 seconds
      setTimeout(() => {
        messageDiv.classList.add("hidden");
      }, 5000);
    } catch (error) {
      messageDiv.textContent = "Failed to sign up. Please try again.";
      messageDiv.className = "error";
      messageDiv.classList.remove("hidden");
      console.error("Error signing up:", error);
    }
  });

  // Initialize app
  restoreSession()
    .catch((error) => {
      console.error("Error restoring session:", error);
      updateAuthUI(null, null);
    })
    .finally(fetchActivities);
});

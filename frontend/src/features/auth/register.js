import { api, initializeCsrf } from "../../api/client.js";

export function mountRegistrationForm(container) {
  const section = document.createElement("section");

  section.innerHTML = `
    <h2>Create account</h2>

    <form id="pc89-register">
      <input
        name="email"
        type="email"
        placeholder="Email"
        autocomplete="email"
        required
      />

      <input
        name="full_name"
        type="text"
        placeholder="Full name"
      />

      <input
        name="company"
        type="text"
        placeholder="Company"
      />

      <input
        name="password"
        type="password"
        placeholder="Password"
        autocomplete="new-password"
        minlength="8"
        required
      />

      <button type="submit">Register</button>
    </form>

    <p id="pc89-register-message" role="status"></p>
  `;

  container.append(section);

  const form = section.querySelector("form");
  const message = section.querySelector(
    "#pc89-register-message"
  );

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const button = form.querySelector("button");
    const data = Object.fromEntries(
      new FormData(form).entries()
    );

    button.disabled = true;
    message.textContent = "Creating account...";

    try {
      await initializeCsrf();

      const response = await api.post(
        "users/register/",
        data
      );

      message.textContent = response.data.message;
      form.reset();

    } catch (error) {
      const details = error.response?.data;

      message.textContent = details
        ? JSON.stringify(details)
        : "Unable to connect to the server.";

    } finally {
      button.disabled = false;
    }
  });
}

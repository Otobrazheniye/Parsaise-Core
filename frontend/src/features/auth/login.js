import { api, initializeCsrf } from "../../api/client.js";
import {
  setAccessToken, clearAccessToken,
} from "./session.js";


export function mountLoginForm(container) {
  const section = document.createElement("section");

  section.className = "auth-login";

  section.innerHTML = `
    <h2>Sign in</h2>

    <form id="pc89-login">
      <label for="login-email">Email</label>
      <input
        id="login-email"
        name="email"
        type="email"
        placeholder="Email"
        autocomplete="email"
        required
      />

      <label for="login-password">Password</label>
      <input
        id="login-password"
        name="password"
        type="password"
        placeholder="Password"
        autocomplete="current-password"
        required
      />

      <button type="submit">Sign in</button>
    </form>

    <p id="pc89-login-message" role="status"></p>
  `;

  container.append(section);

  const form = section.querySelector("form");
  const message = section.querySelector(
    "#pc89-login-message");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const button = form.querySelector("button");
    const data = Object.fromEntries(
      new FormData(form).entries());

    button.disabled = true;
    message.textContent = "Signing in...";

    try {
      await initializeCsrf();

      // Step 1: Authenticate
      const response = await api.post(
        "users/login/",
        data
      );

      // Step 2: Store Access Token in memory
      const access = response.data.access;

      setAccessToken(access);

      // Step 3: Request protected profile
      const profile = await api.get(
        "users/me/",
        {
          headers: {
            Authorization: `Bearer ${access}`,
          },
        }
      );

      const user = profile.data;

      message.textContent =
        `Welcome, ${user.full_name || user.email}!`;

      form.reset();

    } 
    catch (error) {
      clearAccessToken();

      const details = error.response?.data;

      message.textContent =
        details?.non_field_errors?.[0] ||
        details?.detail ||
        "Login failed. Check your credentials.";

      console.error(
        "Authentication error:",
        error.response?.status ?? error.message
      );

    } 
    finally {button.disabled = false;}
  });
}

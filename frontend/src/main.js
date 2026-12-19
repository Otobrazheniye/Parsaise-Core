import './styles/main.scss'
import { initializeCsrf } from "./api/client.js";
import { mountRegistrationForm } from './features/auth/register.js';
import { mountLoginForm } from './features/auth/login.js';
import { restoreSession } from './features/auth/session.js';


initializeCsrf()
  .then((data) => {
    console.log("Django API connected:", data.message);})
  .catch((error) => {
    console.error("Django API error:",error.response?.status ?? error.message);
  });


const app = document.querySelector('#app')

if (!app) {
  throw new Error('App root element not found')
}

app.innerHTML = `
  <header class="header">
    <a class="logo" href="#">
      PARADISE <span>CORE 89</span>
    </a>

    <nav aria-label="Main navigation">
      <a href="#about">About</a>
      <a href="#departments">Departments</a>
      <a href="#access">Access</a>
    </nav>
  </header>

  <main>
    <section class="hero" id="about">
      <div class="hero__content">
        <p class="eyebrow">PARADISE / CORE 89</p>
        <h1>
          A MODULAR<br />
          MANAGEMENT<br />
          <span>PLATFORM.</span>
        </h1>
        <p class="description">
          A unified entry point for independent
          departments, secure operations and
          coordinated business processes.
        </p>
        <a class="button" href="#departments">
          Explore platform
        </a>
      </div>
    </section>

    <section class="departments" id="departments">
      <h2>Initial departments</h2>

      <div class="department-grid">
        <article class="department-card">
          <span>01 / LOGISTICS</span>
          <h3>Logistics</h3>
          <p>Fleet, orders and shipments.</p>
        </article>

        <article class="department-card">
          <span>02 / MEDICAL</span>
          <h3>Medical</h3>
          <p>Patients, visits and scheduling.</p>
        </article>
      </div>
    </section>

    <section class="access" id="access">
      <h2>Authorized access</h2>
    <p>
      Create an account or sign in to access the platform.
      New accounts require administrator approval.
    </p>

    </section>
  </main>

  <footer class="footer">
    PARADISE CORE 89 / DEVELOPMENT BUILD
  </footer>
`

const accessSection = document.querySelector("#access");

mountRegistrationForm(accessSection);
mountLoginForm(accessSection);


//
const sessionStatus = document.createElement("p");

sessionStatus.id = "pc89-session-status";
sessionStatus.setAttribute("role", "status");
sessionStatus.textContent = "Checking session...";

document.querySelector("#access").append(sessionStatus);

restoreSession()
  .then((user) => {
    if (user) {
      sessionStatus.textContent =
        `Session restored: ${user.full_name || user.email}`;

      console.log("Session restored successfully.");
    } else {
      sessionStatus.textContent = "";
      console.log("No active session.");
    }
  })
  .catch((error) => {
    sessionStatus.textContent =
      "Unable to restore session.";

    console.error(
      "Session restoration error:",
      error.response?.status ?? error.message
    );
  });


import { api, initializeCsrf } from "../../api/client.js";

let accessToken = null;

export function setAccessToken(token) {
  accessToken = token;
}

export function getAccessToken() {
  return accessToken;
}

export function clearAccessToken() {
  accessToken = null;
}

export async function restoreSession() {
  // 1. Подготовка CSRF защиты
  await initializeCsrf();

  try {
    // 2. Browser отправляет HttpOnly Refresh Cookie.
    const refreshResponse = await api.post(
      "users/refresh/",
      {}
    );

    // 3. Возвращает новый Access Token.
    const access = refreshResponse.data.access;
    setAccessToken(access);

    // 4. запрос текущего профиля пофиля пользователя
    const profileResponse = await api.get(
      "users/me/",
      {
        headers: {
          Authorization: `Bearer ${access}`,
        },
      }
    );

    return profileResponse.data;

  } catch (error) {
    clearAccessToken();

    // Отсутствует файл cookie, срок действия токена истек или доступ отозван
    if ([400, 401].includes(error.response?.status)) {
      return null;
    }

    // Network и unexpected errors обрабатываются пользовательским интерфейсом
    throw error;
  }
}

import axios from "axios";

export const api = axios.create({
  baseURL: "/api/",
  //Общий префикс Django API
  withCredentials: true,
  //Разрешает работу с cookie

  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",

  timeout: 10000,
  //Ограничение ожидания ответа 10 сек.
});

export async function initializeCsrf() {
  const response = await api.get("users/csrf/");
  return response.data;
}

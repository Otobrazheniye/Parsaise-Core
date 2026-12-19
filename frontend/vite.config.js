import { defineConfig } from "vite";

export default defineConfig({
  server: {
    port: 5173,
    strictPort: true,

    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});


// Зачем нужен Proxy?
// - Браузер открывает http://127.0.0.1:5173.
// - Frontend обращается к /api/users/csrf/.
// - Vite перенаправляет запрос на Django http://127.0.0.1:8000/api/users/csrf/.
// Для браузера это выглядит как обращение к одному origin, что упрощает работу с cookie и Axios. Это стандартный механизм Vite.
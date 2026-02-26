export const CONFIG = {
  API_BASE_URL: "https://taomnoma.yuksalish-maktablari.uz/api",
  PATHS: {
    LOGIN: "/auth/login",        // kerak bo‘lsa backendga moslab o‘zgartirasiz
    CALCULATE: "/calculate",
    ME: "/auth/me"               // optional
  },
  STORAGE_KEYS: {
    TOKEN: "yuksalish_token",
    ROLE: "yuksalish_role",
    USERNAME: "yuksalish_username"
  }
};

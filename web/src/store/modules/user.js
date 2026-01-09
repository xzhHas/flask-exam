import { getInfo, login, logout } from "@/api/login";
import defAva from "@/assets/images/profile.jpg";
import { getToken, removeToken, setToken } from "@/utils/auth";
import { isEmpty, isHttp } from "@/utils/validate";

const user = {
  state: {
    token: getToken(),
    id: "",
    name: "",
    avatar: "",
    roles: [],
    permissions: [],
  },

  mutations: {
    SET_TOKEN: (state, token) => {
      state.token = token;
    },
    SET_ID: (state, id) => {
      state.id = id;
    },
    SET_NAME: (state, name) => {
      state.name = name;
    },
    SET_AVATAR: (state, avatar) => {
      state.avatar = avatar;
    },
    SET_ROLES: (state, roles) => {
      state.roles = roles;
    },
    SET_PERMISSIONS: (state, permissions) => {
      state.permissions = permissions;
    },
  },

  actions: {
    // 登录
    Login({ commit }, userInfo) {
      const email = userInfo.email.trim();
      const code = userInfo.code;
      return new Promise((resolve, reject) => {
        login(email, code)
          .then((res) => {
            setToken(res.token);
            commit("SET_TOKEN", res.token);

            // Use returned info if available to avoid separate GetInfo call
            if (res.user) {
              const user = res.user;
              let avatar = user.avatar || "";
              if (!isHttp(avatar)) {
                const base = process.env.VUE_APP_STATIC_DOMAIN || process.env.VUE_APP_BASE_API;
                avatar = isEmpty(avatar) ? defAva : base + avatar;
              }
              if (res.roles && res.roles.length > 0) {
                commit("SET_ROLES", res.roles);
                commit("SET_PERMISSIONS", res.permissions);
              } else {
                commit("SET_ROLES", ["ROLE_DEFAULT"]);
              }
              commit("SET_ID", user.id);
              commit("SET_NAME", user.userName);
              commit("SET_AVATAR", avatar);
            }

            resolve();
          })
          .catch((error) => {
            reject(error);
          });
      });
    },

    // 获取用户信息
    GetInfo({ commit, state }) {
      return new Promise((resolve, reject) => {
        getInfo()
          .then((res) => {
            const user = res.user;
            let avatar = user.avatar || "";
            if (!isHttp(avatar)) {
              const base = process.env.VUE_APP_STATIC_DOMAIN || process.env.VUE_APP_BASE_API;
              avatar = isEmpty(avatar) ? defAva : base + avatar;
            }
            if (res.roles && res.roles.length > 0) {
              // 验证返回的roles是否是一个非空数组
              commit("SET_ROLES", res.roles);
              commit("SET_PERMISSIONS", res.permissions);
            } else {
              commit("SET_ROLES", ["ROLE_DEFAULT"]);
            }
            commit("SET_ID", user.id);
            commit("SET_NAME", user.userName);
            commit("SET_AVATAR", avatar);
            resolve(res);
          })
          .catch((error) => {
            reject(error);
          });
      });
    },

    // 退出系统
    LogOut({ commit, state }) {
      return new Promise((resolve, reject) => {
        logout(state.token)
          .then(() => {
            commit("SET_TOKEN", "");
            commit("SET_ROLES", []);
            commit("SET_PERMISSIONS", []);
            removeToken();
            resolve();
          })
          .catch((error) => {
            commit("SET_TOKEN", "");
            commit("SET_ROLES", []);
            commit("SET_PERMISSIONS", []);
            removeToken();
            resolve();
          });
      });
    },

    // 前端 登出
    FedLogOut({ commit }) {
      return new Promise((resolve) => {
        commit("SET_TOKEN", "");
        removeToken();
        resolve();
      });
    },
  },
};

export default user;

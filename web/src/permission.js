import { getToken } from "@/utils/auth";
import { isRelogin } from "@/utils/request";
import { isPathMatch } from "@/utils/validate";
import { Message } from "element-ui";
import NProgress from "nprogress";
import "nprogress/nprogress.css";
import router from "./router";
import store from "./store";

NProgress.configure({ showSpinner: false });

const whiteList = ["/login", "/register"];

const isWhiteList = (path) => {
  return whiteList.some((pattern) => isPathMatch(pattern, path));
};

router.beforeEach((to, from, next) => {
  NProgress.start();
  if (getToken()) {
    to.meta.title && store.dispatch("settings/setTitle", to.meta.title);
    /* has token*/
    if (to.path === "/login") {
      next({ path: "/" });
      NProgress.done();
    } else if (isWhiteList(to.path)) {
      next();
    } else {
      if (store.getters.roles.length === 0) {
        // 判断当前用户是否已拉取完user_info信息
        store
          .dispatch("GetInfo")
          .then(() => {
            isRelogin.show = false;
            store
              .dispatch("GenerateRoutes", store.getters.roles)
              .then((accessRoutes) => {
                router.addRoutes(accessRoutes);
                next({ ...to, replace: true });
              });
          })
          .catch((err) => {
            store.dispatch("LogOut").then(() => {
              if (!(err && (err.code === 401 || err.status === 401))) {
                Message.error(err.msg || err);
              }
              next({ path: "/" });
            });
          });
      } else {
        if (store.getters.permission_routes.length === 0) {
          store
            .dispatch("GenerateRoutes", store.getters.roles)
            .then((accessRoutes) => {
              router.addRoutes(accessRoutes);
              next({ ...to, replace: true });
            });
        } else {
          next();
        }
      }
    }
  } else {
    // 没有token
    if (isWhiteList(to.path)) {
      // 在免登录白名单，直接进入
      next();
    } else {
      next(`/login?redirect=${encodeURIComponent(to.fullPath)}`); // 否则全部重定向到登录页
      NProgress.done();
    }
  }
});

router.afterEach(() => {
  NProgress.done();
});

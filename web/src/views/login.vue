<template>
  <div class="login-wrapper">
    <div class="login-container">
      <el-card class="box-card">
        <div slot="header" class="clearfix">
          <span class="title">登录 - 仁爱社团在线考试系统</span>
        </div>
        <el-form :model="form" :rules="rules" ref="form" label-width="0">
          <el-form-item prop="email">
            <el-input v-model="form.email" prefix-icon="el-icon-message" placeholder="请输入邮箱"></el-input>
          </el-form-item>
          <el-form-item prop="code">
            <el-row :gutter="10">
              <el-col :span="14">
                <el-input v-model="form.code" prefix-icon="el-icon-key" placeholder="请输入验证码"
                  @keyup.enter.native="handleLogin"></el-input>
              </el-col>
              <el-col :span="10">
                <el-button :disabled="sending || countdown > 0" type="primary" plain @click="handleSendCode"
                  style="width:100%">
                  {{ countdown > 0 ? countdown + 's后重试' : (sending ? '发送中...' : '发送验证码') }}
                </el-button>
              </el-col>
            </el-row>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="loading" @click="handleLogin" style="width:100%; font-size: 16px;">登
              录</el-button>
          </el-form-item>
          <div class="tips">
            没有账号？<router-link to="/register" class="link">立即注册</router-link>
          </div>
        </el-form>
      </el-card>
    </div>
  </div>
</template>

<script>
import { sendCode } from "@/api/login";

export default {
  name: "Login",
  data() {
    return {
      form: {
        email: "",
        code: ""
      },
      loading: false,
      sending: false,
      countdown: 0,
      rules: {
        email: [{ required: true, message: "请输入邮箱", trigger: "blur" }],
        code: [{ required: true, message: "请输入验证码", trigger: "blur" }]
      }
    };
  },
  methods: {
    handleSendCode() {
      this.$refs.form.validateField("email", (valid) => {
        if (valid) return;
        this.sending = true;
        sendCode({ email: this.form.email, scene: 'login' }).then(() => {
          this.$message.success("验证码已发送");
          this.sending = false;
          this.countdown = 60;
          this.timer = setInterval(() => {
            this.countdown--;
            if (this.countdown <= 0) {
              clearInterval(this.timer);
              this.timer = null;
            }
          }, 1000);
        }).catch(() => {
          this.sending = false;
        });
      });
    },
    handleLogin() {
      this.$refs.form.validate((valid) => {
        if (!valid) return;
        this.loading = true;
        this.$store.dispatch("Login", this.form).then(() => {
          // 登录成功后直接跳转，不需要再获取一次 info，因为 Login action 已经处理了
          this.loading = false;
          this.$router.push("/");
        }).catch(err => {
          this.loading = false;
        });
      });
    }
  },
  beforeDestroy() {
    if (this.timer) clearInterval(this.timer);
  }
};
</script>

<style scoped>
.login-wrapper {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background-image: linear-gradient(to right, #4facfe 0%, #00f2fe 100%);
  background-size: cover;
}

.login-container {
  width: 100%;
  max-width: 420px;
  padding: 20px;
}

.box-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.15) !important;
  background: rgba(255, 255, 255, 0.95);
}

.title {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
  display: block;
  text-align: center;
  margin-bottom: 10px;
}

.tips {
  text-align: right;
  font-size: 14px;
  color: #606266;
}

.link {
  color: #409EFF;
  text-decoration: none;
  font-weight: 500;
}

.link:hover {
  text-decoration: underline;
}
</style>

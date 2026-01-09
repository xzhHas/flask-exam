<template>
  <div class="app-container">
    <el-row :gutter="20">
      <el-col :span="8" :xs="24">
        <el-card class="box-card">
          <div slot="header" class="clearfix">
            <span>个人信息</span>
          </div>
          <div>
            <div class="text-center">
              <img :src="avatar" class="user-avatar" />
            </div>
            <ul class="list-group list-group-striped">
              <li class="list-group-item">
                <i class="el-icon-user"></i> 用户名称
                <div class="pull-right">{{ user.userName }}</div>
              </li>
              <li class="list-group-item">
                <i class="el-icon-message"></i> 邮箱
                <div class="pull-right">{{ user.email }}</div>
              </li>
              <li class="list-group-item">
                <i class="el-icon-s-custom"></i> 所属分组
                <div class="pull-right">{{ user.user_type_name || '默认分组' }}</div>
              </li>
              <li class="list-group-item">
                <i class="el-icon-date"></i> 创建日期
                <div class="pull-right">{{ parseTime(user.created_at) }}</div>
              </li>
            </ul>
          </div>
        </el-card>
      </el-col>

    </el-row>
  </div>
</template>

<script>

export default {
  name: "Profile",
  data() {
    return {
      user: {},
      avatar: require("@/assets/images/profile.jpg"),

    };
  },
  created() {
    this.getUser();
  },
  methods: {
    getUser() {
      this.$store.dispatch("GetInfo").then(res => {
        this.user = res.user;
      });
    }
  }
};
</script>

<style scoped>
.list-group-striped>.list-group-item {
  border-left: 0;
  border-right: 0;
  border-radius: 0;
  padding-left: 0;
  padding-right: 0;
}

.list-group {
  padding-left: 0px;
  list-style: none;
}

.list-group-item {
  border-bottom: 1px solid #e7eaec;
  border-top: 1px solid #e7eaec;
  margin-bottom: -1px;
  padding: 11px 0px;
  font-size: 13px;
}

.pull-right {
  float: right !important;
}

.text-center {
  text-align: center;
}

.user-avatar {
  width: 120px;
  height: 120px;
  border-radius: 50%;
}
</style>

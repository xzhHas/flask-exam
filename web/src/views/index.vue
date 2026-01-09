<template>
  <div class="app-container">
    <div v-if="!isAdmin">
      <h2>仁爱社团在线考试系统</h2>
      <p>欢迎使用。本页展示已发布的考试。</p>
      <el-table v-loading="loading" :data="examList" class="mt20">
        <el-table-column label="编号" align="center" prop="id" width="80" />
        <el-table-column label="标题" align="center" prop="title" />
        <el-table-column label="时长(分钟)" align="center" prop="duration_minutes" width="120" />
        <el-table-column label="操作" align="center" width="180">
          <template slot-scope="scope">
            <el-button type="primary" size="mini" @click="goTake(scope.row)">参加考试</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
    <div v-else>
      <h2>欢迎进入后台管理系统</h2>
      <p>请从左侧菜单选择相应的功能进行管理。</p>
      <el-row :gutter="20" class="mt20">
        <el-col :span="6">
          <el-card shadow="hover" @click.native="$router.push('/system/user')">
            <div slot="header"><span>用户管理</span></div>
            <div class="card-body">
              <i class="el-icon-s-custom" style="font-size: 48px; color: #409EFF"></i>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover" @click.native="$router.push('/system/exam')">
            <div slot="header"><span>考试管理</span></div>
            <div class="card-body">
              <i class="el-icon-notebook-1" style="font-size: 48px; color: #67C23A"></i>
            </div>
          </el-card>
        </el-col>
        <el-col :span="6">
          <el-card shadow="hover" @click.native="$router.push('/system/grading')">
            <div slot="header"><span>阅卷管理</span></div>
            <div class="card-body">
              <i class="el-icon-s-check" style="font-size: 48px; color: #E6A23C"></i>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script>
import { listExam } from '@/api/exam';
import { mapGetters } from 'vuex';

export default {
  name: "HomeIndex",
  data() {
    return {
      loading: true,
      examList: []
    }
  },
  computed: {
    ...mapGetters(['roles']),
    isAdmin() {
      return this.roles && this.roles.includes('admin')
    }
  },
  created() {
    if (!this.isAdmin) {
      this.getList();
    } else {
      this.loading = false;
    }
  },
  methods: {
    getList() {
      this.loading = true;
      listExam({ pageNum: 1, pageSize: 10 }).then(response => {
        this.examList = response.data.rows;
        this.loading = false;
      }).catch(() => {
        this.loading = false;
      });
    },
    goTake(row) {
      this.$router.push({ path: '/my-exam/do', query: { examId: row.id } })
    }
  }
}
</script>

<style scoped>
.mt20 {
  margin-top: 20px;
}

.card-body {
  text-align: center;
  padding: 20px 0;
  cursor: pointer;
}
</style>

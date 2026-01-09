<template>
  <div class="app-container">
    <div class="mb8">
      <el-button type="primary" plain icon="el-icon-back" size="mini" @click="handleBack">返回考试列表</el-button>
    </div>

    <el-card shadow="hover" class="mb20">
      <div slot="header">
        <span>{{ exam.title }}</span>
        <el-tag size="mini" class="ml10" :type="statusTagType(exam.status)">{{ statusText(exam.status) }}</el-tag>
      </div>
      <div>
        <p><strong>描述：</strong>{{ exam.description || '-' }}</p>
        <p><strong>允许分组：</strong>{{ (exam.allowed_user_type_names && exam.allowed_user_type_names.length) ?
          exam.allowed_user_type_names.join('、') : '全部' }}</p>
        <p><strong>开始时间：</strong>{{ parseTime(exam.start_time) || '-' }}</p>
        <p><strong>结束时间：</strong>{{ parseTime(endTime) || '-' }}</p>
        <p><strong>时长：</strong>{{ exam.duration_minutes }} 分钟</p>
      </div>
    </el-card>

    <el-table v-loading="loading" :data="questions">
      <el-table-column label="序号" align="center" type="index" width="60" />
      <el-table-column label="类型" align="center" prop="question_type" width="100">
        <template slot-scope="scope">
          <el-tag>{{ typeName(scope.row.question_type) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="分值" align="center" prop="points" width="100" />
      <el-table-column label="内容" prop="content" show-overflow-tooltip />
    </el-table>
  </div>
</template>

<script>
import { getExamDetail } from "@/api/exam";

export default {
  name: "ExamDetail",
  data() {
    return {
      loading: true,
      examId: null,
      exam: {},
      questions: []
    };
  },
  computed: {
    endTime() {
      if (!this.exam || !this.exam.start_time || !this.exam.duration_minutes) return null;
      const start = new Date(this.exam.start_time);
      return new Date(start.getTime() + (Number(this.exam.duration_minutes) || 0) * 60000);
    }
  },
  created() {
    this.examId = Number(this.$route.query.examId);
    this.loadDetail();
  },
  methods: {
    loadDetail() {
      this.loading = true;
      getExamDetail(this.examId).then(res => {
        this.exam = res.data;
        this.questions = res.data.questions || [];
        this.loading = false;
      });
    },
    handleBack() {
      this.$router.push({ path: "/system/exam" });
    },
    typeName(type) {
      const map = { choice: '选择题', essay: '简答题', code: '编程题' };
      return map[type] || type;
    },
    statusText(s) {
      return s === 'published' ? '已发布' : (s === 'ongoing' ? '进行中' : (s === 'ended' ? '已结束' : '草稿'));
    },
    statusTagType(s) {
      return s === 'published' ? 'success' : (s === 'ongoing' ? 'warning' : (s === 'ended' ? 'danger' : 'info'));
    },
    parseTime(time) {
      if (!time) return '';
      const d = new Date(time);
      const pad = (n) => (n < 10 ? '0' + n : n);
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    }
  }
};
</script>

<style scoped>
.mb8 {
  margin-bottom: 8px;
}

.mb20 {
  margin-bottom: 20px;
}

.ml10 {
  margin-left: 10px;
}

.nowrap {
  white-space: nowrap;
}
</style>

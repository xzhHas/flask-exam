<template>
  <div class="app-container">
    <el-table v-loading="loading" :data="list">
      <el-table-column label="考试标题" align="center" prop="exam_title" />
      <el-table-column label="提交时间" align="center" prop="submit_time">
        <template slot-scope="scope">
          <span>{{ parseTime(scope.row.submit_time) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="得分" align="center" prop="total_score">
        <template slot-scope="scope">
          <span v-if="scope.row.status === 'graded'"
            :class="scope.row.total_score >= 60 ? 'text-success' : 'text-danger'">{{ scope.row.total_score }}</span>
          <span v-else>等待评分</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status">
        <template slot-scope="scope">
          <el-tag :type="scope.row.status === 'graded' ? 'success' : 'warning'">{{ scope.row.status === 'graded' ? '已评分'
            : '待评分' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width">
        <template slot-scope="scope">
          <el-button size="mini" type="text" icon="el-icon-view" @click="handleView(scope.row)">查看详情</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 详情对话框 -->
    <el-dialog title="考试详情" :visible.sync="open" width="800px" append-to-body fullscreen>
      <div v-if="currentSubmission" class="history-container">
        <div class="info-header">
          <h3>{{ currentSubmission.exam_title }}</h3>
          <p>提交时间: {{ parseTime(currentSubmission.submit_time) }} | 得分: {{ currentSubmission.total_score }}</p>
          <div v-if="currentSubmission.admin_feedback" class="feedback-box">
            <strong>管理员反馈:</strong> {{ currentSubmission.admin_feedback }}
          </div>
        </div>

        <div v-for="(ans, index) in currentSubmission.answers" :key="ans.id" class="question-block">
          <el-card shadow="hover">
            <div slot="header">
              <span class="font-bold">第 {{ index + 1 }} 题 ({{ getTypeName(ans.question.question_type) }} / {{
                ans.question.points }} 分)</span>
              <el-tag :type="ans.score > 0 ? 'success' : 'danger'" class="float-right">得分: {{ ans.score }}</el-tag>
            </div>
            <div class="question-content mb10">
              <div v-html="ans.question.content"></div>
            </div>

            <div class="student-answer mb10 p10 bg-gray">
              <strong>作答内容:</strong>
              <div v-if="ans.question.question_type === 'code'" class="code-block">
                <pre>{{ ans.content }}</pre>
              </div>
              <div v-else>{{ ans.content }}</div>
            </div>

            <div v-if="ans.comment" class="teacher-comment p10 bg-warning-light">
              <strong>评语:</strong> {{ ans.comment }}
            </div>
          </el-card>
        </div>
      </div>
      <div slot="footer" class="dialog-footer">
        <el-button @click="open = false">关 闭</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { getMyHistory, getSubmission } from "@/api/exam";

export default {
  name: "ExamHistory",
  data() {
    return {
      loading: true,
      list: [],
      open: false,
      currentSubmission: null
    };
  },
  created() {
    this.getList();
  },
  methods: {
    getList() {
      this.loading = true;
      getMyHistory().then(response => {
        this.list = response.data;
        this.loading = false;
      });
    },
    getTypeName(type) {
      const map = {
        choice: '选择题',
        essay: '简答题',
        code: '编程题'
      };
      return map[type] || '题目';
    },
    handleView(row) {
      if (row.status !== 'graded') {
        this.$message.warning('该记录尚未批改，暂不可查看');
        return;
      }
      this.loading = true;
      getSubmission(row.id).then(response => {
        this.currentSubmission = response.data;
        this.open = true;
        this.loading = false;
      });
    }
  }
};
</script>

<style scoped>
.history-container {
  padding: 20px;
}

.question-block {
  margin-bottom: 20px;
}

.bg-gray {
  background-color: #f8f8f8;
}

.bg-warning-light {
  background-color: #fdf6ec;
  color: #e6a23c;
}

.p10 {
  padding: 10px;
}

.mb10 {
  margin-bottom: 10px;
}

.font-bold {
  font-weight: bold;
}

.float-right {
  float: right;
}

.text-success {
  color: #67C23A;
  font-weight: bold;
}

.text-danger {
  color: #F56C6C;
  font-weight: bold;
}

.feedback-box {
  margin: 10px 0;
  padding: 10px;
  background: #e1f3d8;
  border-radius: 4px;
  color: #67c23a;
}

.code-block pre {
  background: #2d2d2d;
  color: #ccc;
  padding: 10px;
  border-radius: 4px;
  overflow-x: auto;
}
</style>

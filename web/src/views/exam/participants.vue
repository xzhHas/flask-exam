<template>
  <div class="app-container">
    <div class="mb8" v-if="examInfo">
      <el-tag type="info">
        参试用户分组：{{ (examInfo.allowed_user_type_names && examInfo.allowed_user_type_names.length) ?
          examInfo.allowed_user_type_names.join('、') : '全部' }}
      </el-tag>
    </div>
    <el-form :model="queryParams" ref="queryForm" size="small" :inline="true" label-width="68px" class="mb8">
      <el-form-item label="用户姓名" prop="userName">
        <el-input v-model="queryParams.userName" placeholder="请输入用户姓名" clearable style="width: 240px"
          @keyup.enter.native="handleQuery" />
      </el-form-item>
      <el-form-item label="参与状态" prop="participated">
        <el-select v-model="queryParams.participated" placeholder="请选择参与状态" clearable style="width: 240px">
          <el-option label="已参与" value="started" />
          <el-option label="未参与" value="not_started" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuery">搜索</el-button>
        <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>
    <el-table v-loading="loading" :data="list">
      <el-table-column label="用户姓名" align="center" prop="userName" />
      <el-table-column label="邮箱" align="center" prop="email" />
      <el-table-column label="分组" align="center" prop="userType" />
      <el-table-column label="参与状态" align="center">
        <template slot-scope="scope">
          <el-tag :type="scope.row.participated ? 'success' : 'info'">{{ scope.row.participated ? '已参与' : '未参与'
          }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="参与时间" align="center" width="180">
        <template slot-scope="scope">
          <span>{{ parseTime(scope.row.participatedStartTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width">
        <template slot-scope="scope">
          <el-button size="mini" type="text" icon="el-icon-view" @click="handleHistory(scope.row)">查看考试记录</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" :page.sync="queryParams.pageNum" :limit.sync="queryParams.pageSize"
      @pagination="getList" />

    <el-dialog title="已批改考试记录" :visible.sync="historyOpen" width="800px" append-to-body>
      <el-table v-loading="historyLoading" :data="historyList">
        <el-table-column label="考试标题" align="center" prop="exam_title" />
        <el-table-column label="提交时间" align="center" prop="submit_time">
          <template slot-scope="scope">
            <span>{{ parseTime(scope.row.submit_time) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="得分" align="center" prop="total_score">
          <template slot-scope="scope">
            <span :class="scope.row.total_score >= 60 ? 'text-success' : 'text-danger'">{{ scope.row.total_score
              }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" align="center">
          <template slot-scope="scope">
            <el-button size="mini" type="text" icon="el-icon-view" @click="handleView(scope.row)">查看答卷</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div slot="footer" class="dialog-footer">
        <el-button @click="historyOpen = false">关 闭</el-button>
      </div>
    </el-dialog>

    <el-dialog title="考试答卷" :visible.sync="open" width="800px" append-to-body fullscreen>
      <div v-if="currentSubmission" class="participants-container">
        <div class="info-header">
          <h3>{{ currentSubmission.exam_title }} - {{ currentSubmission.student_name }}</h3>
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
import { getExam, getMyHistory, getSubmission, listExamSubmissions } from "@/api/exam";

export default {
  name: "ExamParticipants",
  data() {
    return {
      loading: true,
      total: 0,
      list: [],
      examId: null,
      examInfo: null,
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        userName: null,
        participated: null
      },
      open: false,
      historyOpen: false,
      historyLoading: false,
      historyList: [],
      currentSubmission: null
    };
  },
  created() {
    this.examId = Number(this.$route.query.examId);
    if (this.examId) {
      getExam(this.examId).then(res => {
        this.examInfo = res.data;
      });
    }
    this.getList();
  },
  methods: {
    parseTime(time) {
      if (!time) return '';
      const d = new Date(time);
      const pad = (n) => (n < 10 ? '0' + n : n);
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
    },
    getList() {
      if (!this.examId) {
        this.$message.error("缺少考试ID");
        return;
      }
      this.loading = true;
      listExamSubmissions(this.examId, this.queryParams).then(response => {
        this.list = response.data.rows;
        this.total = response.data.total;
        this.loading = false;
      });
    },
    handleQuery() {
      this.queryParams.pageNum = 1;
      this.getList();
    },
    resetQuery() {
      this.queryParams.userName = null;
      this.queryParams.participated = null;
      this.handleQuery();
    },
    handleHistory(user) {
      this.historyLoading = true;
      this.historyOpen = true;
      getMyHistory(user.userId).then(res => {
        const all = (res.data.list || []);
        const graded = all.filter(s => s.status === 'graded');
        this.historyList = graded;
        this.historyLoading = false;
      }).catch(() => {
        this.historyLoading = false;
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
.participants-container {
  padding: 20px;
}

.info-header {
  margin-bottom: 20px;
}

.mb8 {
  margin-bottom: 8px;
}

.font-bold {
  font-weight: bold;
}

.float-right {
  float: right;
}

.mb10 {
  margin-bottom: 10px;
}

.p10 {
  padding: 10px;
}

.bg-gray {
  background: #f6f6f6;
}

.bg-warning-light {
  background: #fff4e5;
}

.code-block {
  background: #2d2d2d;
  color: #ddd;
  padding: 10px;
  border-radius: 4px;
}

.text-success {
  color: #67C23A;
}

.text-danger {
  color: #F56C6C;
}
</style>

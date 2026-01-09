<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryForm" size="small" :inline="true" v-show="showSearch">
      <el-form-item label="用户姓名" prop="studentName">
        <el-input v-model="queryParams.studentName" placeholder="请输入用户姓名" clearable @keyup.enter.native="handleQuery" />
      </el-form-item>
      <el-form-item label="用户分组" prop="userTypeId">
        <el-select v-model="queryParams.userTypeId" placeholder="请选择分组" clearable style="width: 240px">
          <el-option v-for="t in userTypeOptions" :key="t.id" :label="t.name" :value="t.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="请选择状态" clearable style="width: 240px">
          <el-option label="未批改" value="pending" />
          <el-option label="已批改" value="graded" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuery">搜索</el-button>
        <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="list">
      <el-table-column label="编号" align="center" prop="id" />
      <el-table-column label="考试标题" align="center" prop="exam_title" />
      <el-table-column label="用户姓名" align="center" prop="student_name" />
      <el-table-column label="提交时间" align="center" prop="submit_time">
        <template slot-scope="scope">
          <span>{{ parseTime(scope.row.submit_time) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="总分" align="center" prop="total_score" />
      <el-table-column label="状态" align="center" prop="status">
        <template slot-scope="scope">
          <el-tag :type="scope.row.status === 'graded' ? 'success' : 'warning'">{{ scope.row.status === 'graded' ? '已评分'
            : '待评分' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width">
        <template slot-scope="scope">
          <el-button size="mini" type="text" icon="el-icon-edit" @click="handleGrade(scope.row)">评分</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" :page.sync="queryParams.pageNum" :limit.sync="queryParams.pageSize"
      @pagination="getList" />

    <!-- 评分对话框 -->
    <el-dialog title="阅卷评分" :visible.sync="open" width="800px" append-to-body fullscreen>
      <div v-if="currentSubmission" class="grading-container">
        <div class="info-header">
          <h3>{{ currentSubmission.exam_title }} - {{ currentSubmission.student_name }}</h3>
          <p>提交时间: {{ parseTime(currentSubmission.submit_time) }}</p>
        </div>

        <el-form :model="gradeForm" label-position="top">
          <div v-for="(ans, index) in currentSubmission.answers" :key="ans.id" class="question-block">
            <el-card shadow="hover">
              <div slot="header">
                <span class="font-bold">第 {{ index + 1 }} 题 ({{ getTypeName(ans.question.question_type) }} / {{
                  ans.question.points }} 分)</span>
              </div>
              <div class="question-content mb10">
                <div v-html="ans.question.content"></div>
              </div>

              <div class="student-answer mb10 p10 bg-gray">
                <strong>用户作答:</strong>
                <div v-if="ans.question.question_type === 'code'" class="code-block">
                  <pre>{{ ans.content }}</pre>
                </div>
                <div v-else>{{ ans.content }}</div>
              </div>

              <div class="grading-inputs">
                <el-row :gutter="20">
                  <el-col :span="6">
                    <el-form-item label="得分">
                      <el-input-number v-model="gradeForm.scores[ans.id]" :min="0" :max="ans.question.points"
                        size="small"></el-input-number>
                    </el-form-item>
                  </el-col>
                  <el-col :span="18">
                    <el-form-item label="评语">
                      <el-input v-model="gradeForm.comments[ans.id]" placeholder="输入评语..." size="small"></el-input>
                    </el-form-item>
                  </el-col>
                </el-row>
              </div>
            </el-card>
          </div>

          <el-form-item label="管理员总评" class="mt20">
            <el-input type="textarea" v-model="gradeForm.admin_feedback" rows="3"></el-input>
          </el-form-item>
        </el-form>
      </div>
      <div slot="footer" class="dialog-footer">
        <el-button type="primary" @click="submitGrade">提交评分</el-button>
        <el-button @click="open = false">关 闭</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { getSubmission, gradeSubmission, listGrading } from "@/api/grading";
import { listUserType } from "@/api/system/usertype";

export default {
  name: "Grading",
  data() {
    return {
      loading: true,
      showSearch: true,
      total: 0,
      list: [],
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        studentName: null,
        userTypeId: undefined,
        status: 'pending'
      },
      userTypeOptions: [],
      open: false,
      currentSubmission: null,
      gradeForm: {
        scores: {},
        comments: {},
        admin_feedback: ''
      }
    };
  },
  created() {
    this.getUserTypes();
  },
  methods: {
    getUserTypes() {
      listUserType().then(response => {
        this.userTypeOptions = response.data || [];
        if (typeof this.queryParams.userTypeId === 'undefined') {
          const def = this.userTypeOptions.find(t => t.name === '默认分组');
          this.queryParams.userTypeId = def ? def.id : undefined;
        }
        this.getList();
      });
    },
    getList() {
      this.loading = true;
      listGrading(this.queryParams).then(response => {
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
      this.resetForm("queryForm");
      this.queryParams.status = 'pending';
      const def = this.userTypeOptions.find(t => t.name === '默认分组');
      this.queryParams.userTypeId = def ? def.id : undefined;
      this.handleQuery();
    },
    getTypeName(type) {
      const map = {
        choice: '选择题',
        essay: '简答题',
        code: '编程题'
      };
      return map[type] || '题目';
    },
    handleGrade(row) {
      this.loading = true;
      getSubmission(row.id).then(response => {
        this.currentSubmission = response.data;
        this.open = true;
        this.loading = false;

        // Initialize form
        this.gradeForm.admin_feedback = this.currentSubmission.admin_feedback;
        this.currentSubmission.answers.forEach(ans => {
          this.$set(this.gradeForm.scores, ans.id, ans.score);
          this.$set(this.gradeForm.comments, ans.id, ans.comment);
        });
      });
    },
    submitGrade() {
      this.$confirm('确认提交评分吗?', '提示', { type: 'warning' }).then(() => {
        gradeSubmission(this.currentSubmission.id, this.gradeForm).then(response => {
          this.$modal.msgSuccess("评分成功");
          this.open = false;
          this.getList();
        });
      });
    }
  }
};
</script>

<style scoped>
.grading-container {
  padding: 20px;
}

.question-block {
  margin-bottom: 20px;
}

.bg-gray {
  background-color: #f8f8f8;
}

.p10 {
  padding: 10px;
}

.mb10 {
  margin-bottom: 10px;
}

.mt20 {
  margin-top: 20px;
}

.font-bold {
  font-weight: bold;
}

.code-block pre {
  background: #2d2d2d;
  color: #ccc;
  padding: 10px;
  border-radius: 4px;
  overflow-x: auto;
}
</style>

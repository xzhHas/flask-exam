<template>
  <div class="app-container">
    <div class="mb8">
      <el-button type="primary" plain icon="el-icon-back" size="mini" @click="handleBack">返回考试列表</el-button>
      <template v-if="!isReadOnly">
        <el-button type="primary" plain icon="el-icon-plus" size="mini" @click="handleAdd">新增题目</el-button>
        <el-button type="info" plain icon="el-icon-search" size="mini" @click="handleSelectFromBank">从题库选择</el-button>
        <el-button type="success" plain icon="el-icon-s-promotion" size="mini" @click="handlePublish">发布考试</el-button>
      </template>
      <el-tag v-else type="warning">当前状态仅可查看题目，无法编辑</el-tag>
      <span class="ml10 tips-text">当前总分: {{ usedPoints }} / 100</span>
    </div>

    <el-table v-loading="loading" :data="questionList">
      <el-table-column label="序号" align="center" prop="order" width="50" />
      <el-table-column label="类型" align="center" prop="question_type" width="100">
        <template slot-scope="scope">
          <el-tag>{{ typeName(scope.row.question_type) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="内容" align="center" prop="content" :show-overflow-tooltip="true" />
      <el-table-column label="分值" align="center" prop="points" width="80" />
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width">
        <template slot-scope="scope">
          <el-button v-if="!isReadOnly" size="mini" type="text" icon="el-icon-edit"
            @click="handleUpdate(scope.row)">修改</el-button>
          <el-button v-if="!isReadOnly" size="mini" type="text" icon="el-icon-delete"
            @click="handleDelete(scope.row)">移出</el-button>
          <el-button v-else size="mini" type="text" icon="el-icon-view" @click="handleView(scope.row)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" :page.sync="queryParams.pageNum" :limit.sync="queryParams.pageSize"
      @pagination="getList" />

    <!-- 添加/修改题目对话框 -->
    <el-dialog :title="title" :visible.sync="open" width="600px" append-to-body>
      <el-form ref="form" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="题目类型" prop="question_type">
          <el-select v-model="form.question_type" placeholder="请选择类型" @change="handleTypeChange">
            <el-option label="选择题" value="choice" />
            <el-option label="简答题" value="essay" />
            <el-option label="编程题" value="code" />
          </el-select>
        </el-form-item>
        <el-form-item label="题目内容" prop="content">
          <el-input v-model="form.content" type="textarea" :rows="3" placeholder="请输入题目内容" />
        </el-form-item>
        <el-form-item label="分值" prop="points">
          <el-select v-model="form.points" placeholder="请选择分值">
            <el-option v-for="val in pointOptions" :key="val" :label="val + ' 分'" :value="val"
              :disabled="isPointsOptionDisabled(val)" />
          </el-select>
          <div class="tips">已用分值: {{ usedPoints }} / 100，剩余可分: {{ remainingPoints }}</div>
        </el-form-item>

        <!-- Dynamic Fields -->
        <template v-if="form.question_type === 'choice'">
          <el-form-item label="选项" prop="options">
            <div v-for="(item, index) in form.options" :key="index" class="mb10">
              <el-input v-model="form.options[index]" placeholder="选项内容">
                <template slot="prepend">{{ String.fromCharCode(65 + index) }}</template>
                <el-button slot="append" icon="el-icon-delete" @click="removeOption(index)"></el-button>
              </el-input>
            </div>
            <el-button type="text" @click="addOption">添加选项</el-button>
          </el-form-item>
          <el-form-item label="答案" prop="correct_answer">
            <el-select v-model="form.correct_answer" placeholder="选择正确答案">
              <el-option v-for="(item, index) in form.options" :key="index" :label="String.fromCharCode(65 + index)"
                :value="String.fromCharCode(65 + index)" />
            </el-select>
          </el-form-item>
        </template>

        <template v-if="form.question_type === 'code'">
          <el-form-item label="语言" prop="language">
            <el-select v-model="form.language">
              <el-option label="Python" value="python" />
              <el-option label="C" value="c" />
            </el-select>
          </el-form-item>
        </template>

      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button type="primary" @click="submitForm">确 定</el-button>
        <el-button @click="cancel">取 消</el-button>
      </div>
    </el-dialog>

    <!-- 题库选择对话框 -->
    <el-dialog title="从题库选择" :visible.sync="bankOpen" width="800px" append-to-body>
      <el-form :model="bankQueryParams" ref="bankQueryForm" :inline="true">
        <el-form-item label="关键词" prop="keyword">
          <el-input v-model="bankQueryParams.keyword" placeholder="题目内容" clearable size="small" />
        </el-form-item>
        <el-form-item label="类型" prop="question_type">
          <el-select v-model="bankQueryParams.question_type" placeholder="类型" clearable size="small">
            <el-option label="选择题" value="choice" />
            <el-option label="简答题" value="essay" />
            <el-option label="编程题" value="code" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" icon="el-icon-search" size="mini" @click="getBankList">搜索</el-button>
        </el-form-item>
      </el-form>

      <el-table v-loading="bankLoading" :data="bankList" @selection-change="handleSelectionChange">
        <el-table-column type="selection" width="55" align="center" />
        <el-table-column label="类型" align="center" prop="question_type" width="80">
          <template slot-scope="scope">
            <el-tag size="mini">{{ typeName(scope.row.question_type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="内容" align="center" prop="content" :show-overflow-tooltip="true" />
        <el-table-column label="分值" align="center" prop="points" width="60" />
      </el-table>

      <pagination v-show="bankTotal > 0" :total="bankTotal" :page.sync="bankQueryParams.pageNum"
        :limit.sync="bankQueryParams.pageSize" @pagination="getBankList" />

      <div slot="footer" class="dialog-footer">
        <el-button type="primary" @click="submitBankSelection" :disabled="!selectedQuestions.length">确 定</el-button>
        <el-button @click="bankOpen = false">取 消</el-button>
      </div>
    </el-dialog>

    <!-- 查看题目详情 -->
    <el-dialog title="题目详情" :visible.sync="viewOpen" width="600px" append-to-body>
      <div v-if="viewQuestion">
        <p><strong>类型：</strong>{{ typeName(viewQuestion.question_type) }}</p>
        <p><strong>分值：</strong>{{ viewQuestion.points }}</p>
        <div><strong>内容：</strong></div>
        <div v-html="viewQuestion.content"></div>
      </div>
      <div slot="footer" class="dialog-footer">
        <el-button @click="viewOpen = false">关 闭</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { addExamQuestion, getExam, publishExam, removeExamQuestion } from "@/api/exam";
import { listQuestion, updateQuestion } from "@/api/question"; // Global CRUD

export default {
  name: "ExamQuestion",
  data() {
    return {
      loading: true,
      total: 0,
      questionList: [],
      title: "",
      open: false,
      viewOpen: false,
      viewQuestion: null,
      examId: null,
      realTotalPoints: 0,
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        examId: null
      },
      form: {},
      pointOptions: [1, 5, 10, 15, 20, 30],
      originalPoints: 0,
      examStatus: "draft",
      rules: {
        content: [{ required: true, message: "内容不能为空", trigger: "blur" }],
        question_type: [{ required: true, message: "类型不能为空", trigger: "change" }],
        points: [{ required: true, message: "分值不能为空", trigger: "blur" }]
      },
      // Bank Select
      bankOpen: false,
      bankLoading: false,
      bankList: [],
      bankTotal: 0,
      bankQueryParams: {
        pageNum: 1,
        pageSize: 10,
        keyword: null,
        question_type: null
      },
      selectedQuestions: []
    };
  },
  created() {
    this.examId = this.$route.query.examId;
    this.queryParams.examId = this.examId;
    if (this.examId) {
      getExam(this.examId).then(res => {
        this.examStatus = res.data.status || "draft";
        if (res.data.questions) {
          this.realTotalPoints = res.data.questions.reduce((sum, q) => sum + (q.points || 0), 0);
        }
      });
      this.getList();
    }
  },
  computed: {
    usedPoints() {
      return this.realTotalPoints || this.questionList.reduce((sum, q) => sum + (q.points || 0), 0);
    },
    remainingPoints() {
      const base = this.usedPoints - (this.form.id ? (this.originalPoints || 0) : 0);
      return Math.max(100 - base, 0);
    },
    isReadOnly() {
      return ['published', 'ongoing', 'ended'].includes(this.examStatus);
    }
  },
  methods: {
    getList() {
      this.loading = true;
      // Using global listQuestion with examId filter (which backend must support or we use exam-specific list)
      // Wait, listQuestion is global. We need listExamQuestions.
      // The backend has /exam/<id>/detail which returns all questions, or we can use listQuestion if it supports exam_id.
      // My question.py list_questions doesn't check exam_id.
      // But wait, the original code used `listQuestion` with `queryParams`.
      // The original backend `list_questions` (in exam.py? no, it wasn't there).
      // Ah, the original code used `listQuestion` calling `/question/list`.
      // And my new `question.py` has `list_questions` calling `/question/list`.
      // But it DOES NOT filter by `exam_id`.
      // This means the current `getList` will return ALL questions from the bank!
      // This is WRONG. The exam question list should only show questions for THIS exam.
      // I need a way to list questions FOR AN EXAM.
      // The `getExam` returns full details (questions included).
      // But for pagination, I might need a specific endpoint or just rely on `getExam` if list is small.
      // Or, I should filter in frontend if I use `getExam`.
      // Let's check `backend/app/api/exam.py`. `get_exam` (line 706) returns `exam.to_dict()`, which includes `questions`.
      // The `Question` schema in `models.py` defines `questions` relationship on Exam.
      // So `getExam` returns all questions.
      // The original `question.vue` used `listQuestion` which called `/question/list`.
      // Where was `/question/list` defined before? It must have been there.
      // I probably overwrote it or it was in `exam.py` and I missed it?
      // No, I checked `exam.py` and didn't see `list_questions`.
      // Maybe it was in `common.py` or `system.py`? Or I just missed it.
      // Regardless, I need to fix this.
      // I will implement `getList` using `getExam` (since questions are usually < 100).
      // Or I can add `list_exam_questions` endpoint.
      // Given the requirement for pagination, let's just use client-side pagination on `getExam` result for now, 
      // OR better, add `list_exam_questions` to `exam.py`.
      // I'll stick to what the code implies: `listQuestion` with `examId`.
      // I need to update `backend/app/api/question.py` to support filtering by `exam_id`? 
      // No, `question.py` is global bank.
      // I should add `list_questions_for_exam` in `exam.py` at `/exam/<id>/questions`.
      // But for now, to minimize backend changes, I'll rely on `getExam` returning all questions and handle pagination in frontend?
      // No, the original code had server-side pagination.
      // Let's look at `web/src/views/exam/question.vue` again. It calls `listQuestion`.
      // If I look at the `listQuestion` in `api/question.js`, it calls `/question/list`.
      // My new `/question/list` in `question.py` supports filtering? 
      // It supports `keyword`, `q_type`. Not `exam_id`.

      // FIX: I will modify `backend/app/api/question.py` to support `exam_id` filter?
      // No, that couples bank with exam.
      // I should use `getExam` result.
      // Wait, `getExam` returns `questions` list.
      // I will change `getList` in `question.vue` to use `getExam` and paginate locally.
      // This is safer and easier.

      getExam(this.examId).then(res => {
        const allQuestions = res.data.questions || [];
        this.total = allQuestions.length;
        this.realTotalPoints = allQuestions.reduce((sum, q) => sum + (q.points || 0), 0);

        // Manual Pagination
        const start = (this.queryParams.pageNum - 1) * this.queryParams.pageSize;
        const end = start + this.queryParams.pageSize;
        this.questionList = allQuestions.slice(start, end);
        this.loading = false;
      });
    },
    refreshData() {
      this.getList();
    },
    handleView(row) {
      this.viewQuestion = row;
      this.viewOpen = true;
    },
    typeName(type) {
      const map = { choice: '选择题', essay: '简答题', code: '编程题' };
      return map[type] || type;
    },
    handleBack() {
      this.$router.push({ path: '/system/exam' });
    },
    handlePublish() {
      if (this.usedPoints < 60 || this.usedPoints > 100) {
        this.$message.warning("当前总分必须在60-100分之间，无法发布");
        return;
      }
      this.$modal.confirm('确认发布考试吗？发布后将无法修改题目。').then(() => {
        return publishExam(this.examId);
      }).then(() => {
        this.$modal.msgSuccess("发布成功");
        this.handleBack();
      }).catch((err) => {
        if (err !== 'cancel') {
          this.$message.error(err.msg || err.message || "发布失败");
        }
      });
    },
    cancel() {
      this.open = false;
      this.reset();
    },
    reset() {
      this.form = {
        id: null,
        exam_id: this.examId,
        content: null,
        question_type: 'choice',
        points: null,
        options: ['', '', '', ''],
        correct_answer: null,
        language: 'python'
      };
      this.originalPoints = 0;
      this.resetForm("form");
    },
    handleAdd() {
      this.reset();
      this.open = true;
      this.title = "新增并添加到试卷"; // Changed title
      const remain = this.remainingPoints;
      const allowed = this.pointOptions.filter(v => v <= remain);
      this.form.points = allowed.length ? Math.max.apply(null, allowed) : null;
    },
    handleUpdate(row) {
      this.reset();
      this.form = JSON.parse(JSON.stringify(row));
      this.originalPoints = row.points || 0;
      if (this.form.extra_data) {
        const extra = this.form.extra_data;
        if (extra.options) this.form.options = extra.options;
        if (extra.correct_answer) this.form.correct_answer = extra.correct_answer;
        if (extra.language) this.form.language = extra.language;
      }
      if (this.form.question_type === 'choice' && !Array.isArray(this.form.options)) {
        this.$set(this.form, 'options', []);
      }
      this.open = true;
      this.title = "修改题目";
    },
    handleDelete(row) {
      this.$modal.confirm('确认将该题目移出试卷吗？(题库中仍保留)').then(() => {
        return removeExamQuestion(this.examId, row.id);
      }).then(() => {
        this.refreshData();
        this.$modal.msgSuccess("移出成功");
      });
    },
    handleTypeChange() {
      if (this.form.question_type === 'choice') {
        if (!Array.isArray(this.form.options)) {
          this.$set(this.form, 'options', ['', '']);
        }
      } else {
        this.form.options = [];
        this.form.correct_answer = null;
      }
    },
    addOption() {
      if (!Array.isArray(this.form.options)) {
        this.$set(this.form, 'options', []);
      }
      this.form.options.push('');
    },
    removeOption(index) {
      if (!Array.isArray(this.form.options)) return;
      this.form.options.splice(index, 1);
    },
    isPointsOptionDisabled(val) {
      const base = this.usedPoints - (this.form.id ? this.originalPoints : 0);
      return base + val > 100;
    },
    submitForm() {
      this.$refs["form"].validate(valid => {
        if (valid) {
          const base = this.usedPoints - (this.form.id ? this.originalPoints : 0);
          if (base + (this.form.points || 0) > 100) {
            this.$message.error("总分不能超过100分");
            return;
          }
          if (this.form.id != null) {
            // Update Global Question
            updateQuestion(this.form).then(response => {
              this.$modal.msgSuccess("修改成功");
              this.open = false;
              this.refreshData();
            });
          } else {
            // Add New to Exam (Create + Link)
            this.form.exam_id = this.examId;
            addExamQuestion(this.form).then(response => {
              this.$modal.msgSuccess("新增成功");
              this.open = false;
              this.refreshData();
            });
          }
        }
      });
    },
    // Bank Logic
    handleSelectFromBank() {
      this.bankOpen = true;
      this.getBankList();
    },
    getBankList() {
      this.bankLoading = true;
      listQuestion(this.bankQueryParams).then(res => {
        this.bankList = res.data.rows;
        this.bankTotal = res.data.total;
        this.bankLoading = false;
      });
    },
    handleSelectionChange(selection) {
      this.selectedQuestions = selection;
    },
    submitBankSelection() {
      const promises = this.selectedQuestions.map(q => {
        return addExamQuestion({
          exam_id: this.examId,
          question_id: q.id
        });
      });
      Promise.all(promises).then(() => {
        this.$modal.msgSuccess("添加成功");
        this.bankOpen = false;
        this.refreshData();
      }).catch(err => {
        this.$message.error("部分题目添加失败，可能已存在");
        this.refreshData();
      });
    }
  }
};
</script>
<style scoped>
.mb10 {
  margin-bottom: 10px;
}

.mb8 {
  margin-bottom: 8px;
}

.ml10 {
  margin-left: 10px;
}

.tips-text {
  font-size: 14px;
  color: #606266;
}
</style>

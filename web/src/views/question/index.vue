<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryForm" :inline="true" v-show="showSearch" label-width="68px">
      <el-form-item label="题目内容" prop="keyword">
        <el-input v-model="queryParams.keyword" placeholder="请输入题目内容" clearable size="small"
          @keyup.enter.native="handleQuery" />
      </el-form-item>
      <el-form-item label="题目类型" prop="question_type">
        <el-select v-model="queryParams.question_type" placeholder="请选择类型" clearable size="small">
          <el-option label="选择题" value="choice" />
          <el-option label="简答题" value="essay" />
          <el-option label="编程题" value="code" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuery">搜索</el-button>
        <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div class="mb8">
      <el-button type="primary" plain icon="el-icon-plus" size="mini" @click="handleAdd">新增题目</el-button>
    </div>

    <el-table v-loading="loading" :data="questionList">
      <el-table-column label="ID" align="center" prop="id" width="60" />
      <el-table-column label="类型" align="center" prop="question_type" width="100">
        <template slot-scope="scope">
          <el-tag>{{ typeName(scope.row.question_type) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="内容" align="center" prop="content" :show-overflow-tooltip="true" />
      <el-table-column label="默认分值" align="center" prop="points" width="80" />
      <el-table-column label="创建时间" align="center" prop="created_at" width="160" />
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width">
        <template slot-scope="scope">
          <el-button size="mini" type="text" icon="el-icon-edit" @click="handleUpdate(scope.row)">修改</el-button>
          <el-button size="mini" type="text" icon="el-icon-delete" @click="handleDelete(scope.row)">删除</el-button>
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
        <el-form-item label="默认分值" prop="points">
          <el-input-number v-model="form.points" :min="1" :max="100" label="分值"></el-input-number>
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
          <!-- Removed template field as per user context preference, or keep simple? User didn't specify, keeping as per exam/question.vue logic -->
        </template>

      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button type="primary" @click="submitForm">确 定</el-button>
        <el-button @click="cancel">取 消</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { addQuestion, delQuestion, listQuestion, updateQuestion } from "@/api/question";

export default {
  name: "QuestionBank",
  data() {
    return {
      loading: true,
      showSearch: true,
      total: 0,
      questionList: [],
      title: "",
      open: false,
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        keyword: null,
        question_type: null
      },
      form: {},
      rules: {
        content: [{ required: true, message: "内容不能为空", trigger: "blur" }],
        question_type: [{ required: true, message: "类型不能为空", trigger: "change" }],
        points: [{ required: true, message: "分值不能为空", trigger: "blur" }]
      }
    };
  },
  created() {
    this.getList();
  },
  methods: {
    getList() {
      this.loading = true;
      listQuestion(this.queryParams).then(response => {
        this.questionList = response.data.rows;
        this.total = response.data.total;
        this.loading = false;
      });
    },
    typeName(type) {
      const map = { choice: '选择题', essay: '简答题', code: '编程题' };
      return map[type] || type;
    },
    handleQuery() {
      this.queryParams.pageNum = 1;
      this.getList();
    },
    resetQuery() {
      this.queryParams.keyword = null;
      this.queryParams.question_type = null;
      this.handleQuery();
    },
    cancel() {
      this.open = false;
      this.reset();
    },
    reset() {
      this.form = {
        id: null,
        content: null,
        question_type: 'choice',
        points: 10,
        options: ['', '', '', ''],
        correct_answer: null,
        language: 'python'
      };
      this.resetForm("form");
    },
    handleAdd() {
      this.reset();
      this.open = true;
      this.title = "新增题目";
    },
    handleUpdate(row) {
      this.reset();
      this.form = JSON.parse(JSON.stringify(row));
      // Map extra_data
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
      this.$modal.confirm('确认删除该题目吗？如果已被试卷引用将无法删除。').then(function () {
        return delQuestion(row.id);
      }).then(() => {
        this.getList();
        this.$modal.msgSuccess("删除成功");
      }).catch((e) => { });
    },
    handleTypeChange() {
      if (this.form.question_type === 'choice') {
        if (!Array.isArray(this.form.options)) {
          this.$set(this.form, 'options', ['', '', '', '']);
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
    submitForm() {
      this.$refs["form"].validate(valid => {
        if (valid) {
          if (this.form.id != null) {
            updateQuestion(this.form).then(response => {
              this.$modal.msgSuccess("修改成功");
              this.open = false;
              this.getList();
            });
          } else {
            addQuestion(this.form).then(response => {
              this.$modal.msgSuccess("新增成功");
              this.open = false;
              this.getList();
            });
          }
        }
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
</style>

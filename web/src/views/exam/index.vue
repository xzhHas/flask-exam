<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryForm" size="small" :inline="true" v-show="showSearch" label-width="68px">
      <el-form-item label="考试标题" prop="title">
        <el-input v-model="queryParams.title" placeholder="请输入考试标题" clearable @keyup.enter.native="handleQuery" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuery">搜索</el-button>
        <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" plain icon="el-icon-plus" size="mini" @click="handleAdd">新增</el-button>
      </el-col>
      <right-toolbar :showSearch.sync="showSearch" @queryTable="getList"></right-toolbar>
    </el-row>

    <el-table v-loading="loading" :data="examList">
      <el-table-column label="编号" align="center" prop="id" />
      <el-table-column label="标题" align="center" prop="title" width="150" show-overflow-tooltip />
      <el-table-column label="描述" align="center" width="280">
        <template slot-scope="scope">
          <div class="nowrap" :title="scope.row.description">{{ scope.row.description }}</div>
          <div class="nowrap text-muted" style="font-size: 12px;">
            <el-tag type="success"
              v-if="scope.row.allowed_user_type_names && scope.row.allowed_user_type_names.includes('社团用户-大一')">允许分组：社团用户-大一</el-tag>
            <span v-else>允许分组：{{ (scope.row.allowed_user_type_names && scope.row.allowed_user_type_names.length) ?
              scope.row.allowed_user_type_names.join('、') : '全部' }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="时长(分钟)" align="center" prop="duration_minutes" width="100" />
      <el-table-column label="考试区间" align="center" min-width="340">
        <template slot-scope="scope">
          <div v-if="scope.row.start_time && scope.row.duration_minutes">
            <div class="nowrap">开始：{{ parseTime(scope.row.start_time) }}</div>
            <div class="nowrap">结束：{{
              parseTime(
                new Date(new Date(scope.row.start_time).getTime() + (Number(scope.row.duration_minutes) || 0) * 60000)
              )
            }}</div>
          </div>
          <div v-else>
            <div class="nowrap">开始：-</div>
            <div class="nowrap">结束：-</div>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="状态" align="center" prop="status">
        <template slot-scope="scope">
          <el-tag
            :type="scope.row.status === 'published' ? 'success' : (scope.row.status === 'draft' ? 'info' : 'warning')">
            {{ scope.row.status === 'published' ? '已发布' : (scope.row.status === 'ongoing' ? '进行中' : (scope.row.status
              === 'ended' ? '已结束' : '草稿')) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" align="center" prop="created_at" width="180">
        <template slot-scope="scope">
          <span>{{ parseTime(scope.row.created_at) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width" width="520">
        <template slot-scope="scope">
          <el-button v-if="scope.row.status === 'draft'" size="mini" type="text" icon="el-icon-edit"
            @click="handleUpdate(scope.row)">修改</el-button>
          <el-button v-else size="mini" type="text" icon="el-icon-document"
            @click="handleDetail(scope.row)">详情</el-button>
          <el-button size="mini" type="text" icon="el-icon-s-order" @click="handleQuestions(scope.row)">{{
            scope.row.status === 'draft' ? '题目' : '题目(仅查看)' }}</el-button>
          <el-button size="mini" type="text" icon="el-icon-data-line" @click="handleStats(scope.row)">统计</el-button>
          <el-button size="mini" type="text" icon="el-icon-view" @click="handleParticipants(scope.row)">参试用户</el-button>
          <el-button size="mini" type="text" icon="el-icon-delete" :disabled="scope.row.status !== 'draft'"
            @click="handleDelete(scope.row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" :page.sync="queryParams.pageNum" :limit.sync="queryParams.pageSize"
      @pagination="getList" />

    <!-- 统计对话框 -->
    <el-dialog title="考试统计" :visible.sync="statsOpen" width="600px" append-to-body>
      <div v-if="statsData" class="stats-container">
        <el-row :gutter="20" class="mb20 text-center">
          <el-col :span="6">
            <div class="stat-item">
              <div class="stat-value">{{ statsData.total_submissions }}</div>
              <div class="stat-label">总提交</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="stat-item">
              <div class="stat-value">{{ statsData.graded_submissions }}</div>
              <div class="stat-label">已阅卷</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="stat-item">
              <div class="stat-value">{{ statsData.avg_score }}</div>
              <div class="stat-label">平均分</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="stat-item">
              <div class="stat-value">{{ statsData.pass_rate }}%</div>
              <div class="stat-label">及格率</div>
            </div>
          </el-col>
        </el-row>

        <div class="mb20 text-center">
          <el-tag type="success">最高分: {{ statsData.max_score }}</el-tag>
          <el-tag type="danger" class="ml10">最低分: {{ statsData.min_score }}</el-tag>
        </div>

        <h4>分数分布</h4>
        <div class="distribution-chart">
          <div v-for="(count, range) in statsData.distribution" :key="range" class="dist-row">
            <span class="dist-label">{{ range }}</span>
            <el-progress :percentage="getPercentage(count)" :format="() => count + '人'" class="dist-bar"></el-progress>
          </div>
        </div>
      </div>
    </el-dialog>

    <!-- 添加或修改考试对话框 -->
    <el-dialog :title="title" :visible.sync="open" width="500px" append-to-body>
      <el-form ref="form" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="考试标题" prop="title">
          <el-input v-model="form.title" placeholder="请输入考试标题" :disabled="dialogReadOnly" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" placeholder="请输入内容" :disabled="dialogReadOnly" />
        </el-form-item>
        <el-form-item label="允许分组" prop="allowedUserTypeIds">
          <el-select v-model="form.allowedUserTypeIds" multiple filterable clearable collapse-tags placeholder="请选择分组"
            style="width: 100%" :disabled="dialogReadOnly" @change="onAllowedTypesChange" @clear="onAllowedTypesClear">
            <el-option v-for="t in userTypeOptions" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="开始时间" prop="start_time">
          <el-date-picker v-model="form.start_time" type="datetime" placeholder="请选择开始时间" :disabled="dialogReadOnly"
            value-format="yyyy-MM-dd'T'HH:mm:ss">
          </el-date-picker>
        </el-form-item>
        <el-form-item label="时长" prop="duration_minutes">
          <el-input-number v-model="form.duration_minutes" :min="1" label="时长(分钟)"
            :disabled="dialogReadOnly"></el-input-number>
        </el-form-item>
      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button type="primary" :disabled="dialogReadOnly" @click="submitForm">保 存</el-button>
        <el-button @click="cancel">取 消</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { addExam, delExam, getExam, getExamStats, listExam, updateExam } from "@/api/exam";
import { listUserType } from "@/api/system/usertype";

export default {
  name: "Exam",
  data() {
    return {
      // 遮罩层
      loading: true,
      // 显示搜索条件
      showSearch: true,
      // 总条数
      total: 0,
      // 考试表格数据
      examList: [],
      // 弹出层标题
      title: "",
      // 是否显示弹出层
      open: false,
      statsOpen: false,
      statsData: null,
      userTypeOptions: [],
      // 查询参数
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        title: null
      },
      // 表单参数
      form: {},
      // 表单校验
      rules: {
        title: [
          { required: true, message: "考试标题不能为空", trigger: "blur" }
        ],
        duration_minutes: [
          { required: true, message: "时长不能为空", trigger: "blur" }
        ],
        allowedUserTypeIds: []
      }
    };
  },
  created() {
    this.getList();
    this.getUserTypes();
  },
  activated() {
    this.getList();
  },
  watch: {
    $route(to, from) {
      if (to.path === this.$route.path) {
        this.getList();
      }
    }
  },
  computed: {
    dialogReadOnly() {
      return this.form && this.form.id != null && ['published', 'ongoing', 'ended'].includes(this.form.status);
    }
  },
  methods: {
    getUserTypes() {
      listUserType().then(response => {
        this.userTypeOptions = response.data || [];
      });
    },
    onAllowedTypesChange(val) {
      const ids = Array.isArray(val) ? val.map(x => Number(x)) : [];
      this.$set(this.form, 'allowedUserTypeIds', ids);
    },
    onAllowedTypesClear() {
      this.$set(this.form, 'allowedUserTypeIds', []);
    },
    /** 查询考试列表 */
    getList() {
      this.loading = true;
      listExam(this.queryParams).then(response => {
        this.examList = response.data.rows;
        this.total = response.data.total;
        this.loading = false;
      });
    },
    handleParticipants(row) {
      const examId = row.id;
      this.$router.push({ path: '/system/participants', query: { examId } });
    },
    // 取消按钮
    cancel() {
      this.open = false;
      this.reset();
    },
    // 表单重置
    reset() {
      this.form = {
        id: null,
        title: null,
        description: null,
        start_time: null,
        allowedUserTypeIds: [],
        duration_minutes: 60,
        status: 'draft'
      };
      this.resetForm("form");
    },
    /** 搜索按钮操作 */
    handleQuery() {
      this.queryParams.pageNum = 1;
      this.getList();
    },
    /** 重置按钮操作 */
    resetQuery() {
      this.resetForm("queryForm");
      this.handleQuery();
    },
    /** 新增按钮操作 */
    handleAdd() {
      this.reset();
      this.open = true;
      this.title = "添加考试";
    },
    /** 修改按钮操作 */
    handleUpdate(row) {
      if (['published', 'ongoing', 'ended'].includes(row.status)) {
        this.$message.error('当前状态无法进行修改操作');
        return;
      }
      this.reset();
      const id = row.id || this.ids
      getExam(id).then(response => {
        this.form = response.data;
        const ids = this.form.allowedUserTypeIds || this.form.allowed_user_types || [];
        const normalized = Array.isArray(ids) ? ids.map(x => Number(x)) : [];
        this.$set(this.form, 'allowedUserTypeIds', normalized);
        if (this.form.start_time) {
          const d = new Date(this.form.start_time);
          const pad = (n) => (n < 10 ? '0' + n : n);
          this.form.start_time = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
        }
        this.open = true;
        this.title = "修改考试";
      });
    },
    /** 列表发布 */
    handleDetail(row) {
      const examId = row.id;
      this.$router.push({ path: '/system/exam-detail', query: { examId } });
    },
    /** 题目按钮操作 */
    handleQuestions(row) {
      const examId = row.id;
      this.$router.push({ path: '/system/question', query: { examId: examId } });
    },
    /** 统计按钮操作 */
    handleStats(row) {
      this.statsOpen = true;
      this.statsData = null;
      getExamStats(row.id).then(response => {
        this.statsData = response.data;
      });
    },
    getPercentage(count) {
      if (!this.statsData || this.statsData.total_submissions === 0) return 0;
      return (count / this.statsData.total_submissions) * 100;
    },
    /** 删除按钮操作 */
    handleDelete(row) {
      const id = row.id;
      this.$modal.confirm('是否确认删除考试编号为"' + id + '"的数据项？').then(function () {
        return delExam(id);
      }).then(() => {
        this.getList();
        this.$modal.msgSuccess("删除成功");
      }).catch(() => { });
    },
    /** 提交按钮 */
    submitForm() {
      this.$refs["form"].validate(valid => {
        if (valid) {
          if (this.form.id != null) {
            const ids = Array.isArray(this.form.allowedUserTypeIds) ? this.form.allowedUserTypeIds.map(x => Number(x)) : [];
            const payload = Object.assign({}, this.form, { allowedUserTypeIds: ids, status: 'draft' });
            updateExam(payload).then(response => {
              this.$modal.msgSuccess("修改成功");
              this.open = false;
              this.getList();
            });
          } else {
            const ids = Array.isArray(this.form.allowedUserTypeIds) ? this.form.allowedUserTypeIds.map(x => Number(x)) : [];
            const payload = Object.assign({}, this.form, { allowedUserTypeIds: ids, status: 'draft' });
            addExam(payload).then(response => {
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
.mb8 {
  margin-bottom: 8px;
}

.nowrap {
  white-space: nowrap;
}

.stat-item {
  text-align: center;
  padding: 10px;
  background: #f8f8f8;
  border-radius: 4px;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #409EFF;
}

.stat-label {
  color: #666;
  margin-top: 5px;
}

.text-center {
  text-align: center;
}

.mb20 {
  margin-bottom: 20px;
}

.ml10 {
  margin-left: 10px;
}

.dist-row {
  display: flex;
  align-items: center;
  margin-bottom: 10px;
}

.dist-label {
  width: 80px;
  font-size: 12px;
}

.dist-bar {
  flex: 1;
}
</style>

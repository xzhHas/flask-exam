<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryForm" size="small" :inline="true" v-show="showSearch" label-width="68px">
      <el-form-item label="考试标题" prop="title">
        <el-input v-model="queryParams.title" placeholder="请输入考试标题" clearable @keyup.enter.native="handleQuery" />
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

    <el-table v-loading="loading" :data="examList">
      <el-table-column label="编号" align="center" prop="id" />
      <el-table-column label="标题" align="center" prop="title" />
      <el-table-column label="描述" align="center" prop="description" />
      <el-table-column label="时长(分钟)" align="center" prop="duration_minutes" />
      <el-table-column label="开始时间" align="center" prop="start_time" width="180">
        <template slot-scope="scope">
          <span>{{ parseTime(scope.row.start_time) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="参与状态" align="center" width="120">
        <template slot-scope="scope">
          <el-tag :type="scope.row.is_submitted ? 'danger' : (scope.row.has_started ? 'success' : 'info')">
            {{ scope.row.is_submitted ? '已完成' : (scope.row.has_started ? '进行中' : '未参与') }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" class-name="small-padding fixed-width">
        <template slot-scope="scope">
          <el-button size="mini" type="primary" icon="el-icon-video-play" :disabled="scope.row.is_submitted"
            @click="handleStart(scope.row)">
            {{ scope.row.is_submitted ? '已完成' : '参加考试' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" :page.sync="queryParams.pageNum" :limit.sync="queryParams.pageSize"
      @pagination="getList" />
  </div>
</template>

<script>
import { listExam } from "@/api/exam";

export default {
  name: "MyExam",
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
      // 查询参数
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        title: null,
        participated: null
      }
    };
  },
  created() {
    this.getList();
  },
  methods: {
    parseTime(time) {
      if (!time) return '';
      const d = new Date(time);
      const pad = (n) => (n < 10 ? '0' + n : n);
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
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
    /** 搜索按钮操作 */
    handleQuery() {
      this.queryParams.pageNum = 1;
      this.getList();
    },
    /** 重置按钮操作 */
    resetQuery() {
      this.queryParams.title = null;
      this.queryParams.participated = null;
      this.handleQuery();
    },
    /** 参加考试按钮操作 */
    handleStart(row) {
      const examId = row.id;
      this.$router.push({ path: '/my-exam/do', query: { examId: examId } });
    }
  }
};
</script>

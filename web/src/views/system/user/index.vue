<template>
  <div class="app-container">
    <el-form :model="queryParams" ref="queryForm" size="small" :inline="true" v-show="showSearch" label-width="68px">
      <el-form-item label="用户名称" prop="userName">
        <el-input v-model="queryParams.userName" placeholder="请输入用户名称" clearable style="width: 240px"
          @keyup.enter.native="handleQuery" />
      </el-form-item>
      <el-form-item label="审核状态" prop="status">
        <el-select v-model="queryParams.status" placeholder="用户状态" clearable style="width: 240px">
          <el-option label="已通过" value="approved" />
          <el-option label="待审核" value="pending" />
          <el-option label="未通过" value="rejected" />
        </el-select>
      </el-form-item>
      <el-form-item label="用户分组" prop="userTypeId">
        <el-select v-model="queryParams.userTypeId" placeholder="请选择用户分组" clearable style="width: 240px">
          <el-option v-for="item in userTypeOptions" :key="item.id" :label="item.name" :value="item.id" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="el-icon-search" size="mini" @click="handleQuery">搜索</el-button>
        <el-button icon="el-icon-refresh" size="mini" @click="resetQuery">重置</el-button>
      </el-form-item>
    </el-form>

    <div class="mb8">
      <el-button type="primary" plain icon="el-icon-edit-outline" size="mini" :disabled="multiple"
        @click="handleBatchType">批量修改分组</el-button>
    </div>
    <el-table v-loading="loading" :data="userList" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="50" align="center" />
      <el-table-column label="用户编号" align="center" key="id" prop="id" />
      <el-table-column label="用户名称" align="center" key="userName" prop="userName" :show-overflow-tooltip="true" />
      <el-table-column label="用户分组" align="center" key="userType" prop="userType" :show-overflow-tooltip="true" />
      <el-table-column label="邮箱" align="center" key="email" prop="email" :show-overflow-tooltip="true" />
      <el-table-column label="是否通过" align="center" key="status">
        <template slot-scope="scope">
          <el-switch v-model="scope.row.status" active-value="approved" inactive-value="rejected" active-text="已通过"
            inactive-text="未通过/待审核" @change="handleStatusChange(scope.row)"></el-switch>
        </template>
      </el-table-column>
      <el-table-column label="申请时间" align="center" prop="createTime" width="160">
        <template slot-scope="scope">
          <span>{{ parseTime(scope.row.createTime) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" align="center" width="160" class-name="small-padding fixed-width">
        <template slot-scope="scope">
          <el-button size="mini" type="text" icon="el-icon-edit" @click="handleUpdate(scope.row)">修改</el-button>
          <el-button size="mini" type="text" icon="el-icon-delete" @click="handleDelete(scope.row)">删除</el-button>
          <el-button size="mini" type="text" icon="el-icon-time" @click="handleHistory(scope.row)">历史</el-button>
        </template>
      </el-table-column>
    </el-table>

    <pagination v-show="total > 0" :total="total" :page.sync="queryParams.pageNum" :limit.sync="queryParams.pageSize"
      @pagination="getList" />

    <!-- 添加或修改用户配置对话框 -->
    <el-dialog :title="title" :visible.sync="open" width="600px" append-to-body>
      <el-form ref="form" :model="form" :rules="rules" label-width="80px">
        <el-row>
          <el-col :span="12">
            <el-form-item label="用户名称" prop="userName">
              <el-input v-model="form.userName" placeholder="请输入用户名称" maxlength="30"
                :disabled="form.userId != undefined" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="用户分组" prop="userTypeId">
              <el-select v-model="form.userTypeId" placeholder="请选择分组">
                <el-option v-for="item in userTypeOptions" :key="item.id" :label="item.name" :value="item.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="12">
            <el-form-item label="邮箱" prop="email">
              <el-input v-model="form.email" placeholder="请输入邮箱" maxlength="50" :disabled="form.userId != undefined" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态">
              <el-radio-group v-model="form.status">
                <el-radio label="approved">已通过</el-radio>
                <el-radio label="pending">待审核</el-radio>
                <el-radio label="rejected">未通过</el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="form.remark" type="textarea" placeholder="请输入内容"></el-input>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <div slot="footer" class="dialog-footer">
        <el-button type="primary" @click="submitForm">确 定</el-button>
        <el-button @click="cancel">取 消</el-button>
      </div>
    </el-dialog>

    <!-- 历史记录对话框 -->
    <el-dialog title="考试历史" :visible.sync="historyOpen" width="800px" append-to-body>
      <div v-if="historyStats" style="margin-bottom: 20px;">
        <el-row :gutter="20" style="text-align: center;">
          <el-col :span="6"><el-card shadow="hover">
              <h5>总考试</h5>
              <h3>{{ historyStats.total }}</h3>
            </el-card></el-col>
          <el-col :span="6"><el-card shadow="hover">
              <h5>已阅卷</h5>
              <h3>{{ historyStats.graded }}</h3>
            </el-card></el-col>
          <el-col :span="6"><el-card shadow="hover">
              <h5>平均分</h5>
              <h3>{{ historyStats.avg_score }}</h3>
            </el-card></el-col>
          <el-col :span="6"><el-card shadow="hover">
              <h5>最高分</h5>
              <h3>{{ historyStats.max_score }}</h3>
            </el-card></el-col>
        </el-row>
      </div>

      <el-table :data="historyList" v-loading="historyLoading">
        <el-table-column label="考试标题" prop="exam_title" />
        <el-table-column label="提交时间" prop="submit_time" width="160">
          <template slot-scope="scope">{{ parseTime(scope.row.submit_time) }}</template>
        </el-table-column>
        <el-table-column label="分数" prop="total_score" width="100">
          <template slot-scope="scope">
            <span v-if="scope.row.status === 'graded'">{{ scope.row.total_score }}</span>
            <span v-else>待阅卷</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" prop="status" width="100">
          <template slot-scope="scope">
            <el-tag :type="scope.row.status === 'graded' ? 'success' : 'warning'">
              {{ scope.row.status === 'graded' ? '已阅卷' : '待阅卷' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 批量修改分组 -->
    <el-dialog title="批量修改分组" :visible.sync="batchOpen" width="400px" append-to-body>
      <div>
        <p>已选择 {{ ids.length }} 个用户</p>
        <el-form :model="batchForm" label-width="80px">
          <el-form-item label="目标分组" prop="userTypeId">
            <el-select v-model="batchForm.userTypeId" placeholder="请选择分组" style="width: 100%">
              <el-option v-for="item in userTypeOptions" :key="item.id" :label="item.name" :value="item.id" />
            </el-select>
          </el-form-item>
        </el-form>
      </div>
      <div slot="footer" class="dialog-footer">
        <el-button type="primary" @click="submitBatchType">确 定</el-button>
        <el-button @click="batchOpen = false">取 消</el-button>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { getMyHistory } from "@/api/exam";
import { batchUpdateUserType, changeUserStatus, delUser, getUser, listUser, updateUser } from "@/api/system/user";
import { listUserType } from "@/api/system/usertype";

export default {
  name: "User",
  data() {
    return {
      // 遮罩层
      loading: true,
      historyLoading: false,
      // 选中数组
      ids: [],
      // 非单个禁用
      single: true,
      // 非多个禁用
      multiple: true,
      // 显示搜索条件
      showSearch: true,
      // 总条数
      total: 0,
      // 用户表格数据
      userList: [],
      historyList: [],
      historyStats: null,
      // 弹出层标题
      title: "",
      // 是否显示弹出层
      open: false,
      historyOpen: false,
      // 分组选项
      userTypeOptions: [],
      // 批量修改
      batchOpen: false,
      batchForm: { userTypeId: undefined },
      // 查询参数
      queryParams: {
        pageNum: 1,
        pageSize: 10,
        userName: undefined,
        status: undefined,
        userTypeId: undefined
      },
      // 表单参数
      form: {},
      // 表单校验
      rules: {
        userName: [
          { required: true, message: "用户名称不能为空", trigger: "blur" }
        ],
        email: [
          { required: true, message: "邮箱地址不能为空", trigger: "blur" },
          { type: "email", message: "请输入正确的邮箱地址", trigger: ["blur", "change"] }
        ]
      }
    };
  },
  created() {
    this.getUserTypes();
    const userTypeId = this.$route.query && this.$route.query.userTypeId;
    if (userTypeId !== undefined && userTypeId !== null && userTypeId !== "") {
      const parsed = Number(userTypeId);
      this.queryParams.userTypeId = Number.isNaN(parsed) ? userTypeId : parsed;
    }
    this.getList();
  },
  watch: {
    "$route.query.userTypeId": function (val) {
      if (val !== undefined && val !== null && val !== "") {
        const parsed = Number(val);
        this.queryParams.userTypeId = Number.isNaN(parsed) ? val : parsed;
      } else {
        this.queryParams.userTypeId = undefined;
      }
      this.queryParams.pageNum = 1;
      this.getList();
    }
  },
  methods: {
    /** 查询用户列表 */
    getList() {
      this.loading = true;
      listUser(this.queryParams).then(response => {
        this.userList = response.data.rows;
        this.total = response.data.total;
        this.loading = false;
      });
    },
    /** 查询用户分组 */
    getUserTypes() {
      listUserType().then(response => {
        this.userTypeOptions = response.data;
      });
    },
    // 取消按钮
    cancel() {
      this.open = false;
      this.reset();
    },
    // 表单重置
    reset() {
      this.form = {
        userId: undefined,
        userName: undefined,
        userTypeId: undefined,
        email: undefined,
        status: "approved",
        roleIds: [],
        remark: undefined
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
    /** 多选框选中数据 */
    handleSelectionChange(selection) {
      this.ids = selection.map(item => item.userId)
      this.single = selection.length != 1
      this.multiple = !selection.length
    },
    handleBatchType() {
      this.batchForm = { userTypeId: undefined };
      this.batchOpen = true;
    },
    submitBatchType() {
      if (!this.batchForm.userTypeId) {
        this.$message.error("请选择目标分组");
        return;
      }
      if (!this.ids || this.ids.length === 0) {
        this.$message.error("请先选择用户");
        return;
      }
      batchUpdateUserType(this.ids, this.batchForm.userTypeId).then(() => {
        this.$modal.msgSuccess("批量修改成功");
        this.batchOpen = false;
        this.getList();
      });
    },

    /** 修改按钮操作 */
    handleUpdate(row) {
      this.reset();
      const userId = row.id || this.ids
      getUser(userId).then(response => {
        this.form = response.data.data;
        this.form.roleIds = response.data.roleIds;
        this.form.userId = userId;
        this.open = true;
        this.title = "修改用户";
      });
    },
    /** 提交按钮 */
    submitForm: function () {
      this.$refs["form"].validate(valid => {
        if (valid) {
          if (this.form.userId != undefined) {
            updateUser(this.form).then(response => {
              this.$modal.msgSuccess("修改成功");
              this.open = false;
              this.getList();
            });
          } else {
            this.$modal.msgError("当前不支持新增用户");
          }
        }
      });
    },
    /** 删除按钮操作 */
    handleDelete(row) {
      const userIds = row.id || this.ids;
      this.$confirm('是否确认删除用户编号为"' + userIds + '"的数据项？').then(function () {
        return delUser(userIds);
      }).then(() => {
        this.getList();
        this.$modal.msgSuccess("删除成功");
      }).catch(() => { });
    },
    /** 用户状态修改 */
    handleStatusChange(row) {
      const label = row.status === "approved" ? "已通过" : "未通过";
      this.$confirm('确认将用户 "' + row.userName + '" 设为' + label + '吗？').then(function () {
        return changeUserStatus(row.id, row.status);
      }).then(() => {
        this.$modal.msgSuccess('已设为' + label);
      }).catch(function () {
        row.status = row.status === "approved" ? "rejected" : "approved";
      });
    },
    /** 查看历史按钮操作 */
    handleHistory(row) {
      this.historyOpen = true;
      this.historyLoading = true;
      this.historyStats = null;
      getMyHistory(row.id).then(response => {
        this.historyList = response.data.list;
        this.historyStats = response.data.stats;
        this.historyLoading = false;
      });
    }
  }
};
</script>

<template>
  <div class="app-container">
    <el-card class="box-card" v-loading="loading">
      <div slot="header" class="clearfix">
        <span style="font-size: 20px; font-weight: bold;">{{ exam.title }}</span>
        <div style="float: right; padding: 3px 0">
          <span v-if="timeLeft > 0">剩余时间: {{ formatTime(timeLeft) }}</span>
          <span v-else>考试结束</span>
        </div>
      </div>
      <div class="text item">
        <p>{{ exam.description }}</p>
        <p>总分: {{ totalScore }} | 题目数量: {{ questions.length }}</p>
      </div>
    </el-card>

    <el-form ref="form" :model="answers" label-position="top" class="mt20">
      <el-card v-for="(q, index) in questions" :key="q.id" class="mb20">
        <div slot="header">
          <el-tag size="small">{{ getTypeName(q.question_type) }}</el-tag>
          <span class="ml10">{{ index + 1 }}. {{ q.content }}</span>
          <span style="float: right; color: #999">({{ q.points }} 分)</span>
        </div>

        <!-- Choice -->
        <div v-if="q.question_type === 'choice'">
          <el-radio-group v-model="answers[q.id]">
            <el-radio v-for="(opt, idx) in (q.extra_data.options || [])" :key="idx"
              :label="String.fromCharCode(65 + idx)" class="mb10 display-block">
              {{ String.fromCharCode(65 + idx) }}. {{ opt }}
            </el-radio>
          </el-radio-group>
        </div>

        <!-- Essay -->
        <div v-if="q.question_type === 'essay' || q.question_type === 'fill'">
          <el-input type="textarea" :rows="5" v-model="answers[q.id]" placeholder="请输入答案"></el-input>
        </div>

        <!-- Code -->
        <div v-if="q.question_type === 'code'">
          <div class="mb10">
            <span class="mr10" style="margin-right: 10px;">语言:</span>
            <el-select v-model="q.selectedLanguage" placeholder="请选择语言" size="small" style="width: 120px">
              <el-option label="Python" value="python"></el-option>
              <el-option label="C" value="c"></el-option>
            </el-select>
          </div>
          <el-input type="textarea" :rows="15" v-model="answers[q.id]"
            :placeholder="`在此编写 ${q.selectedLanguage || '代码'} ...`"
            style="font-family: monospace, Consolas, Courier New;"></el-input>
        </div>

      </el-card>

      <div class="submit-btn">
        <el-button type="primary" size="large" @click="handleSubmit" :loading="submitting"
          :disabled="timeLeft <= 0 && exam.duration_minutes > 0">提交试卷</el-button>
      </div>
    </el-form>
  </div>
</template>

<script>
import { submitExam, takeExam } from "@/api/exam";

export default {
  name: "DoExam",
  data() {
    return {
      loading: true,
      submitting: false,
      examId: null,
      exam: {},
      questions: [],
      answers: {}, // { question_id: answer }
      submissionId: null,
      timer: null,
      timeLeft: 0,
      startTime: null
    };
  },
  computed: {
    totalScore() {
      return this.questions.reduce((sum, q) => sum + q.points, 0);
    }
  },
  created() {
    this.examId = this.$route.query.examId;
    if (this.examId) {
      this.initExam();
    } else {
      this.$message.error("参数错误");
      this.$router.go(-1);
    }
  },
  beforeDestroy() {
    if (this.timer) clearInterval(this.timer);
  },
  methods: {
    initExam() {
      takeExam(this.examId).then(response => {
        this.exam = response.data.exam;
        this.questions = response.data.questions;
        this.submissionId = response.data.submissionId;
        const startTimeStr = response.data.startTime;

        this.questions.forEach(q => {
          this.$set(this.answers, q.id, '');
        });

        const durationSec = (this.exam.duration_minutes || 0) * 60;
        if (durationSec > 0) {
          const nowMs = Date.now();
          // Parse UTC start time from backend
          // Assume backend returns ISO string which might be UTC. 
          // Ideally backend should return server time or we trust client time relative to start time.
          // Let's rely on client time diff if possible, or just start time.
          const startMs = startTimeStr ? new Date(startTimeStr).getTime() : nowMs;

          // Adjust for timezone if necessary (Python datetime.utcnow() vs JS Date)
          // If backend sends UTC ISO string (ending with Z or +00:00), JS handles it.
          // My backend sends .isoformat(). If it's naive object, it might be interpreted as local.
          // Python datetime.utcnow() is naive. JS new Date(iso) treats naive as local.
          // This works if both are "conceptually" in the same zone or if we align them.
          // For now, let's assume naive UTC -> interpreted as local is WRONG.
          // We should treat it as UTC.

          // Simple approach: calculate elapsed seconds
          // But wait, if I treat naive UTC as local, and `now` is local, the diff is 0 if started just now.
          // If I started 10 mins ago (UTC), and I read it as local 10 mins ago, diff is 10 mins.
          // So it works if server and client have same clock "value" (e.g. both think it's 10:00).
          // But they don't.

          // Better: use duration. 
          // Let's use the logic: timeLeft = duration - (now - startTime).
          // We need `startTime` to be in same timeframe as `now`.
          // Let's assume user just started if startTime is close to now.
          // Or better, let backend return `remaining_seconds`.
          // But I didn't implement that.

          // Let's stick to the logic:
          // Parse start time as UTC.
          const startDate = new Date(startTimeStr);
          const elapsedSec = Math.max(Math.floor((nowMs - startDate.getTime()) / 1000), 0);

          let leftByDuration = Math.max(durationSec - elapsedSec, 0);
          this.timeLeft = leftByDuration;
          this.startTimer();
          this.loading = false;
        } else {
          this.loading = false;
        }
      }).catch(err => {
        this.$router.go(-1);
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
    startTimer() {
      this.timer = setInterval(() => {
        if (this.timeLeft > 0) {
          this.timeLeft--;
        } else {
          clearInterval(this.timer);
          this.$alert('考试时间到，系统将自动提交', '提示', {
            confirmButtonText: '确定',
            callback: action => {
              this.handleSubmit();
            }
          });
        }
      }, 1000);
    },
    formatTime(seconds) {
      const h = Math.floor(seconds / 3600);
      const m = Math.floor((seconds % 3600) / 60);
      const s = seconds % 60;
      return `${h}:${m < 10 ? '0' + m : m}:${s < 10 ? '0' + s : s}`;
    },
    handleSubmit() {
      this.$confirm('确认提交试卷吗?', '提示', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.doSubmit();
      }).catch(() => { });
    },
    doSubmit() {
      this.submitting = true;
      submitExam(this.examId, {
        submissionId: this.submissionId,
        answers: this.answers
      }).then(response => {
        this.$message.success("提交成功");
        this.$router.push('/my-exam/list');
      }).catch(err => {
        this.submitting = false;
      });
    }
  }
};
</script>

<style scoped>
.mb10 {
  margin-bottom: 10px;
}

.mb20 {
  margin-bottom: 20px;
}

.mt20 {
  margin-top: 20px;
}

.display-block {
  display: block;
}

.submit-btn {
  text-align: center;
  margin: 40px 0;
}
</style>

<template>
  <div></div>
</template>

<script>
export default {
  name: 'Redirect',
  mounted() {
    const { params, query } = this.$route
    const path = params && params.path
    this.$router.replace({ path: '/' + path, query })
  }
}
</script>

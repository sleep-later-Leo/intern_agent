<template>
  <!-- 顶部导航栏 -->
  <el-menu :default-active="currentRoute" mode="horizontal" router>
    <el-menu-item index="/knowledge">
      <el-icon><Document /></el-icon>
      <span>知识库问答</span>
    </el-menu-item>
    <el-menu-item index="/resume">
      <el-icon><UserFilled /></el-icon>
      <span>简历优化</span>
    </el-menu-item>
  </el-menu>

  <!-- 路由视图 -->
  <router-view />
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const currentRoute = computed(() => router.currentRoute.value.path)
</script>

<style>
/* 全局样式 */
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: #f5f7fa;
}
#app {
  min-height: 100vh;
}
</style>

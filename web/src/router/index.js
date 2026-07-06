import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/knowledge'
  },
  {
    path: '/knowledge',
    name: 'KnowledgeQA',
    component: () => import('../views/KnowledgeQA.vue')
  },
  {
    path: '/resume',
    name: 'ResumeOptimize',
    component: () => import('../views/ResumeOptimize.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router

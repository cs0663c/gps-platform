import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/LoginView.vue'),
      meta: { guest: true },
    },
    {
      path: '/',
      component: () => import('@/components/layout/AppLayout.vue'),
      meta: { requiresAuth: true },
      children: [
        {
          path: '',
          name: 'Dashboard',
          component: () => import('@/views/DashboardView.vue'),
        },
        {
          path: 'devices',
          name: 'Devices',
          component: () => import('@/views/DeviceListView.vue'),
        },
        {
          path: 'monitor',
          name: 'Monitor',
          component: () => import('@/views/MonitorView.vue'),
        },
        {
          path: 'tracks',
          name: 'Tracks',
          component: () => import('@/views/TrackPlaybackView.vue'),
        },
        {
          path: 'admin/users',
          name: 'AdminUsers',
          component: () => import('@/views/admin/UserManageView.vue'),
          meta: { requiresAdmin: true },
        },
        {
          path: 'admin/config',
          name: 'AdminConfig',
          component: () => import('@/views/admin/SystemConfigView.vue'),
          meta: { requiresAdmin: true },
        },
      ],
    },
  ],
})

router.beforeEach((to, _from, next) => {
  const auth = useAuthStore()

  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    next('/login')
  } else if (to.meta.guest && auth.isLoggedIn) {
    next('/')
  } else if (to.meta.requiresAdmin && !auth.isAdmin) {
    next('/')
  } else {
    next()
  }
})

export default router

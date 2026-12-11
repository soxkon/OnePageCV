import { createRouter, createWebHistory } from 'vue-router'
import { authState, bootstrapAuth } from '../stores/auth'
import LoginView from '../views/LoginView.vue'
import WizardView from '../views/WizardView.vue'
import PreviewView from '../views/PreviewView.vue'
import KbView from '../views/KbView.vue'
import RecordsView from '../views/RecordsView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'login', component: LoginView },
    { path: '/', name: 'wizard', component: WizardView },
    { path: '/preview', name: 'preview', component: PreviewView },
    { path: '/kb', name: 'kb', component: KbView },
    { path: '/records', name: 'records', component: RecordsView },
  ],
})

router.beforeEach(async (to) => {
  if (!authState.ready) {
    await bootstrapAuth()
  }

  if (!authState.loggedIn && to.path !== '/login') {
    return '/login'
  }
  if (authState.loggedIn && to.path === '/login') {
    return '/'
  }
  return true
})

export default router

import store from './store.js';
import { navigate } from './navigation.js';
import { showPopup } from './popups';


function logout() {
  localStorage.removeItem('access_token');
  store.dispatch({
    type: 'AUTH_LOGOUT'
  });
  navigate('/login');
  showPopup({
    header: 'Logged out',
    info: 'You have been logged out.',
    class: 'success'
  });
}


export { logout };

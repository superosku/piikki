import React from 'react';
import { createRoot } from 'react-dom/client';
import { Provider } from 'react-redux';
import { Navigate, createHashRouter, useOutlet, useParams } from 'react-router';
import { RouterProvider } from 'react-router/dom';

import { setRouter } from './../navigation.js';
import store from './../store.js';
import AfterLogin from './after-login.jsx';
import BaseTabs from './add-tab/base-tabs.jsx';
import ChooseOrg from './choose-team/choose-team.jsx';
import CreateTeam from './choose-team/create-team.jsx';
import Log from './log.jsx'
import LoggedInContainer from './logged-in.jsx';
import Login from './login/login.jsx';
import Main from './main.jsx';
import PersonSettings from './settings/person-settings.jsx';
import PersonalSettings from './settings/personal-settings.jsx';
import Register from './login/register.jsx';
import Settings from './settings/settings.jsx';
import TabTypeSettings from './settings/tab-type-settings.jsx';
import TabsContainer from './add-tab/tabs.jsx';
import TabsSelectedContainer from './add-tab/tabs-selected.jsx';
import UnderTeam from './under-team.jsx';
import UserSettings from './settings/user-setings.jsx';


// Class components can't use hooks, so this gives them the address's
// parameters as `params` and the page inside them as `children`
function Page({ component: Component }) {
  const params = useParams();
  const outlet = useOutlet();
  return <Component params={params}>{outlet}</Component>
}

const page = component => <Page component={component} />;

const router = createHashRouter([
  {
    path: '/',
    element: page(Main),
    children: [
      { index: true, element: page(Login) },
      { path: 'login', element: page(Login) },
      { path: 'register', element: page(Register) },
      {
        element: page(LoggedInContainer),
        children: [
          { path: 'after-login', element: page(AfterLogin) },
          { path: 'choose', element: page(ChooseOrg) },
          { path: 'create-team', element: page(CreateTeam) },
          {
            path: ':slug',
            element: page(UnderTeam),
            children: [
              {
                path: 'tab',
                element: page(BaseTabs),
                children: [
                  { index: true, element: page(TabsContainer) },
                  { path: ':personId', element: page(TabsSelectedContainer) }
                ]
              },
              { path: 'log', element: page(Log) },
              {
                path: 'settings',
                element: page(Settings),
                children: [
                  { path: 'tab-types', element: page(TabTypeSettings) },
                  { path: 'persons', element: page(PersonSettings) },
                  { path: 'users', element: page(UserSettings) },
                  { path: 'personal', element: page(PersonalSettings) }
                ]
              }
            ]
          }
        ]
      },
      { path: '*', element: <Navigate to="/" replace /> }
    ]
  }
]);

setRouter(router);

createRoot(document.getElementById('root')).render(
  <Provider store={store}>
    <RouterProvider router={router} />
  </Provider>
);

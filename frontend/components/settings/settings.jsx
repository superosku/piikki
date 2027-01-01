import React from 'react';
import { connect } from 'react-redux';
import { authGet } from './../../api.js';
import store from './../../store.js';
import Spinner from './../misc/spinner.jsx';
import TabItem from './../add-tab/tab-item.jsx';
import { NavLink } from 'react-router';
import PersonalSettings from './personal-settings.jsx';


class Settings extends React.Component {
  render() {
    return <div className="container settings-container padded-container">
      <h2>Settings</h2>
      {
        this.props.currentTeam.is_admin ?
          <div>
            <ul className="settings-menu">
              <li><NavLink to={`/${this.props.currentTeam.slug}/settings/tab-types`}>Tab types</NavLink></li>
              <li><NavLink to={`/${this.props.currentTeam.slug}/settings/persons`}>Persons</NavLink></li>
              <li><NavLink to={`/${this.props.currentTeam.slug}/settings/users`}>Users</NavLink></li>
              <li><NavLink to={`/${this.props.currentTeam.slug}/settings/personal`}>Personal</NavLink></li>
            </ul>
            <div className="settings-data">
              {
                this.props.children ? this.props.children : <p>Choose settings</p>
              }
            </div>
          </div> :
          <PersonalSettings />
      }
    </div>
  }
}


export default connect(function(store) {
  return {
    currentTeam: store.teamState.currentTeam
  }
})(Settings);

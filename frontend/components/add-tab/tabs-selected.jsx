import React from 'react';
import { connect } from 'react-redux';
import PersonListing from './person-listing.jsx'
import AddTab from './add-tab.jsx'


class TabsSelected extends React.Component {
  render() {
    return <div className="tab-container container">
      <PersonListing
        active={true}
      ></PersonListing>
      <AddTab
        // Starts with an empty form when the person changes
        key={this.props.params.personId}
        personId={this.props.params.personId}
      />
    </div>
  }
}


export default connect(
  function(store) {
    return {
      personState: store.personState,
      authenticated: store.authState.authenticated
    }
  }
)(TabsSelected)

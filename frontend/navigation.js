// Lets code outside the router's components change the page. The router
// imports the components, so importing it in them would be circular.
let router;

function setRouter(newRouter) {
  router = newRouter;
}

function navigate(path) {
  router.navigate(path);
}

export { setRouter, navigate };

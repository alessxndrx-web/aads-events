if(location.hash) document.querySelector('[name=token]').value=location.hash.slice(1)
history.replaceState(null,'',location.pathname)
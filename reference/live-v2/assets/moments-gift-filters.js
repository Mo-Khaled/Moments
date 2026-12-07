(() => {
  if (window.momentsGiftFiltersReady) return;
  window.momentsGiftFiltersReady = true;
  const updateLinks = () => {
    document.querySelectorAll('.m-gift-filter-section a[href]').forEach(link => {
      const current = new URL(window.location.href);
      const target = new URL(link.getAttribute('href'), current);
      if (target.origin !== current.origin || target.pathname !== current.pathname) return;
      const group = link.closest('.m-gift-group');
      const kind = group && group.dataset.giftFilter;
      if (!kind) return;
      const params = [...target.searchParams.entries()];
      const keys = kind === 'budget' ? ['filter.v.price.gte','filter.v.price.lte'] :
        kind === 'recipient' ? ['filter.p.m.filter.gender'] : ['filter.p.product_type'];
      keys.forEach(key => current.searchParams.delete(key));
      current.searchParams.delete('page');
      params.forEach(([key,value]) => current.searchParams.set(key,value));
      current.hash = 'ResultsList';
      link.href = current.href;
      const selected = keys.every(key => (new URL(window.location.href)).searchParams.get(key) === current.searchParams.get(key));
      if (selected) link.setAttribute('aria-current','true');
      else link.removeAttribute('aria-current');
    });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',updateLinks,{once:true});
  else updateLinks();
  document.addEventListener('shopify:section:load',updateLinks);
})();

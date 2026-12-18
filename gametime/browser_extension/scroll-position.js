// Preserve the actual scrolling surface, including narrow layouts using the body.
const pending = new WeakMap();
export function scrollRoot(node) {
  for (let current=node; current; current=current.parentElement)
    if (/auto|scroll/.test(getComputedStyle(current).overflowY)) return current;
  return document.scrollingElement;
}
// When only the top of a long list is visible, first bring its bottom edge
// into view. Once revealed, let the browser scroll the list normally.
export function revealBeforeScrolling(list) {
  list.addEventListener("wheel", event => {
    if (!event.cancelable || event.ctrlKey || event.shiftKey || !event.deltaY ||
        Math.abs(event.deltaX) > Math.abs(event.deltaY) || list.scrollHeight <= list.clientHeight) return;
    const root = scrollRoot(list.parentElement);
    const viewport = root === document.scrollingElement
      ? {top: 0, bottom: innerHeight} : root.getBoundingClientRect();
    const rect = list.getBoundingClientRect();
    const down = event.deltaY > 0;
    const hidden = down ? rect.bottom - viewport.bottom : viewport.top - rect.top;
    if (hidden < 1) return;
    const unit = event.deltaMode === 1 ? 32 : event.deltaMode === 2 ? root.clientHeight : 1;
    const before = root.scrollTop;
    root.scrollTop += Math.sign(event.deltaY) * Math.min(Math.ceil(hidden), Math.abs(event.deltaY) * unit);
    if (root.scrollTop !== before) event.preventDefault();
  }, {passive:false});
}

export function keepScroll(node, change, top) {
  const root=scrollRoot(node), previous=pending.get(node);
  const saved={root,top:top??(previous?.moved?root.scrollTop:previous?.top)??root.scrollTop,left:root.scrollLeft,
    padding:previous?.padding??node.style.paddingBottom,moved:false};
  pending.set(node,saved);
  // Keep the old scroll range while an asynchronous view is being populated.
  node.style.paddingBottom=`${Math.max(node.scrollHeight,node.clientHeight)}px`;
  const moved=()=>{saved.moved=true;};
  for(const event of ['wheel','touchmove','keydown'])root.addEventListener(event,moved,{passive:true});
  const restore=()=>{if(!saved.moved){root.scrollTop=saved.top;root.scrollLeft=saved.left;}};
  const finish=()=>{
    for(const event of ['wheel','touchmove','keydown'])root.removeEventListener(event,moved);
    if(pending.get(node)!==saved)return;
    node.style.paddingBottom=saved.padding;pending.delete(node);restore();
  };
  try {
    const result=change();restore();
    if(result?.then)return Promise.resolve(result).finally(finish);
    finish();return result;
  }catch(error){finish();throw error;}
}

document.addEventListener('DOMContentLoaded', function(){
  const term = document.getElementById('terminal');
  const cmd = document.getElementById('cmd');
  function append(text){
    const d = document.createElement('div'); d.className='line'; d.textContent = text; term.appendChild(d); term.scrollTop = term.scrollHeight;
  }
  cmd.addEventListener('keydown', async function(e){
    if(e.key === 'Enter'){
      const c = cmd.value;
      append('$ ' + c);
      cmd.value='';
      try{
        const res = await fetch('/api/exec',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cmd:c})});
        const j = await res.json();
        append(j.out || '');
      }catch(err){
        append('Error: ' + err.message);
      }
    }
  });
});

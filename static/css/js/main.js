// main.js: drag & drop + preview

document.addEventListener("DOMContentLoaded", () => {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("fileInput");
  const imgPreview = document.getElementById("imgPreview");

  function showPreview(file){
    if(!file) return;
    const reader = new FileReader();
    reader.onload = e => {
      imgPreview.innerHTML = "";
      const img = document.createElement("img");
      img.src = e.target.result;
      imgPreview.appendChild(img);
      imgPreview.classList.add("has-img");
    };
    reader.readAsDataURL(file);
  }

  if(dropzone){
    ["dragenter","dragover"].forEach(evt => {
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault(); e.stopPropagation();
        dropzone.classList.add("dragover");
      });
    });

    ["dragleave","drop"].forEach(evt => {
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault(); e.stopPropagation();
        dropzone.classList.remove("dragover");
      });
    });

    dropzone.addEventListener("drop", (e) => {
      const dt = e.dataTransfer;
      const files = dt.files;
      if(files && files[0]){
        fileInput.files = files; // forward to file input (so form will submit it)
        showPreview(files[0]);
      }
    });

    // click on preview should open file dialog
    dropzone.addEventListener("click", () => {
      fileInput.click();
    });

    fileInput.addEventListener("change", (e) => {
      const f = e.target.files[0];
      showPreview(f);
    });
  }
});

// small helper used on login page
function fakeSignup(){
  alert("This demo accepts any username. Enter a username and click Sign In.");
}

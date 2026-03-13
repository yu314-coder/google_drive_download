// ============================================================
// Google Drive View-Only PDF Downloader (Browser Console)
// ============================================================
// Usage: Open a Google Drive PDF preview page, press F12,
//        go to Console tab, paste this entire script, press Enter.
// ============================================================

(async () => {
  // ============ CONFIGURATION ============
  const SCALE = 0.9;           // Image scale (0.5 ~ 1.0). 0.9 = ~170 DPI
  const JPEG_QUALITY = 0.92;   // JPEG quality (0.0 ~ 1.0). 0.92 = visually lossless
  // ========================================

  console.log('📄 Step 1/4: Finding PDF viewer...');
  const sc = document.querySelector('.ndfHFb-c4YZDc-cYSp0e-s2gQvd.ndfHFb-c4YZDc-s2gQvd');
  if (!sc) {
    alert('❌ PDF viewer not found. Make sure you are on a Google Drive PDF preview page.');
    return;
  }

  console.log('📄 Step 2/4: Scrolling to load all pages...');
  const totalHeight = sc.scrollHeight;
  const step = sc.clientHeight;
  for (let p = 0; p <= totalHeight; p += step * 0.8) {
    sc.scrollTop = p;
    await new Promise(r => setTimeout(r, 300));
  }
  sc.scrollTop = 0;
  await new Promise(r => setTimeout(r, 500));

  const imgs = document.querySelectorAll('img[src^="blob"]');
  const n = imgs.length;
  if (!n) {
    alert('❌ No pages found. Try refreshing the page and run again.');
    return;
  }
  console.log(`✅ Found ${n} pages.`);

  console.log('📄 Step 3/4: Converting pages to JPEG...');
  const bufs = [];
  for (let i = 0; i < n; i++) {
    const img = imgs[i];
    const w = Math.round(img.naturalWidth * SCALE);
    const h = Math.round(img.naturalHeight * SCALE);
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    const ctx = c.getContext('2d');
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(img, 0, 0, w, h);
    const blob = await new Promise(r => c.toBlob(r, 'image/jpeg', JPEG_QUALITY));
    bufs.push({ data: await blob.arrayBuffer(), width: w, height: h });
    if ((i + 1) % 10 === 0 || i === n - 1)
      console.log(`   Processed ${i + 1}/${n} pages...`);
  }

  console.log('📄 Step 4/4: Building PDF...');
  const enc = new TextEncoder();
  const chunks = [];
  let byteOffset = 0;
  const objOffsets = {};

  function writeStr(s) {
    const b = enc.encode(s);
    chunks.push(b);
    byteOffset += b.length;
  }
  function writeBytes(buf) {
    const b = new Uint8Array(buf);
    chunks.push(b);
    byteOffset += b.length;
  }
  function markObj(num) {
    objOffsets[num] = byteOffset;
  }

  // PDF Header
  writeStr('%PDF-1.4\n%\xE2\xE3\xCF\xD3\n');

  // Catalog
  markObj(1);
  writeStr('1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n');

  // Pages
  const kidRefs = [];
  for (let i = 0; i < n; i++) kidRefs.push(`${3 + i * 3} 0 R`);
  markObj(2);
  writeStr(`2 0 obj\n<< /Type /Pages /Kids [${kidRefs.join(' ')}] /Count ${n} >>\nendobj\n`);

  // Each page
  for (let i = 0; i < n; i++) {
    const pageObj = 3 + i * 3;
    const imgObj = pageObj + 1;
    const contentObj = pageObj + 2;
    const img = bufs[i];
    const pageW = 595.28;
    const pageH = pageW * (img.height / img.width);
    const contentStr = `q\n${pageW.toFixed(2)} 0 0 ${pageH.toFixed(2)} 0 0 cm\n/Img${i} Do\nQ\n`;
    const contentBytes = enc.encode(contentStr);
    const jpegData = new Uint8Array(img.data);

    // Page object
    markObj(pageObj);
    writeStr(`${pageObj} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${pageW.toFixed(2)} ${pageH.toFixed(2)}] /Contents ${contentObj} 0 R /Resources << /XObject << /Img${i} ${imgObj} 0 R >> >> >>\nendobj\n`);

    // Image XObject (JPEG)
    markObj(imgObj);
    writeStr(`${imgObj} 0 obj\n<< /Type /XObject /Subtype /Image /Width ${img.width} /Height ${img.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpegData.length} >>\nstream\n`);
    writeBytes(jpegData);
    writeStr('\nendstream\nendobj\n');

    // Content stream
    markObj(contentObj);
    writeStr(`${contentObj} 0 obj\n<< /Length ${contentBytes.length} >>\nstream\n`);
    writeBytes(contentBytes);
    writeStr('\nendstream\nendobj\n');
  }

  // Cross-reference table
  const xrefOffset = byteOffset;
  const totalObjs = 2 + n * 3 + 1;
  writeStr('xref\n');
  writeStr(`0 ${totalObjs}\n`);
  writeStr('0000000000 65535 f \n');
  for (let i = 1; i < totalObjs; i++)
    writeStr(String(objOffsets[i]).padStart(10, '0') + ' 00000 n \n');

  // Trailer
  writeStr(`trailer\n<< /Size ${totalObjs} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF\n`);

  // Assemble
  const totalSize = chunks.reduce((a, c) => a + c.length, 0);
  const pdfBytes = new Uint8Array(totalSize);
  let offset = 0;
  for (const chunk of chunks) {
    pdfBytes.set(chunk, offset);
    offset += chunk.length;
  }

  // Download
  const blob = new Blob([pdfBytes], { type: 'application/pdf' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = (document.title.replace(' - Google Drive', '') || 'download') + '.pdf';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);

  console.log(`✅ Done! ${n} pages, ${(totalSize / 1024 / 1024).toFixed(2)} MB`);
})();

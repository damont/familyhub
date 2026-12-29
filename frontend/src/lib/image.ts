/**
 * Phone photos are often 5-10 MB. Shrink them before upload so a cookbook page
 * uploads quickly on mobile data; the picture stays readable at 2000 px.
 * Anything we can't decode (or that is already small) is sent as it is.
 */
const MAX_SIDE = 2000
const SKIP_BELOW_BYTES = 600 * 1024

export async function shrinkImage(file: File): Promise<File> {
  if (file.size < SKIP_BELOW_BYTES || !file.type.startsWith('image/') || file.type === 'image/gif') return file
  try {
    const bitmap = await createImageBitmap(file)
    const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height))
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(bitmap.width * scale)
    canvas.height = Math.round(bitmap.height * scale)
    canvas.getContext('2d')!.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
    bitmap.close()
    const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.85))
    if (!blob || blob.size >= file.size) return file
    return new File([blob], file.name.replace(/\.\w+$/, '') + '.jpg', { type: 'image/jpeg' })
  } catch {
    return file
  }
}

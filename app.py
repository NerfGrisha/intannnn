# --- DCT Steganografi langsung pada JPEG (jpegio) ---
import jpegio as jio
import os
def encode_dct_jpeg(jpeg_path, message, out_path, password=None):
	# Baca JPEG dan ambil blok DCT Y channel
	jimg = jio.read(jpeg_path)
	dct = jimg.coef_arrays[0].copy()  # Y channel
	h, w = dct.shape
	bitarr = str_to_bitarray(message)
	if password:
		bitarr = xor_bitarray(bitarr, password)
	bitarr += [0]*8  # null terminator
	idx = 0
	for i in range(0, h, 8):
		for j in range(0, w, 8):
			block = dct[i:i+8, j:j+8]
			flat = block.flatten()
			for k in range(1, 64):  # skip DC
				if idx < len(bitarr):
					coeff = flat[k]
					if coeff != 0:
						flat[k] = (coeff & ~1) | bitarr[idx]
						idx += 1
			dct[i:i+8, j:j+8] = flat.reshape((8,8))
			if idx >= len(bitarr):
				break
		if idx >= len(bitarr):
			break
	jimg.coef_arrays[0] = dct
	jio.write(jimg, out_path)
	print(f"Stego JPEG saved to {out_path}")

def decode_dct_jpeg(jpeg_path, password=None):
	jimg = jio.read(jpeg_path)
	dct = jimg.coef_arrays[0]
	h, w = dct.shape
	bits = []
	for i in range(0, h, 8):
		for j in range(0, w, 8):
			block = dct[i:i+8, j:j+8]
			flat = block.flatten()
			for k in range(1, 64):
				coeff = flat[k]
				if coeff != 0:
					bits.append(int(coeff) & 1)
				if len(bits) % 8 == 0 and bits[-8:] == [0]*8:
					bit_msg = bits[:-8]
					if password:
						bit_msg = xor_bitarray(bit_msg, password)
					msg = bitarray_to_str(bit_msg)
					print(f"[DECODE JPEG] Pesan terambil: {msg}")
					return msg
	# Jika null-terminator tidak ditemukan
	bit_msg = bits
	if password:
		bit_msg = xor_bitarray(bit_msg, password)
	msg = bitarray_to_str(bit_msg)
	print(f"[DECODE JPEG] Pesan terambil (tanpa null): {msg}")
	return msg
# XOR pada bit array
def xor_bitarray(bitarr, password):
	if not password:
		return bitarr
	pwd_bits = []
	for c in password:
		pwd_bits.extend([int(b) for b in format(ord(c), '08b')])
	out = []
	for i, b in enumerate(bitarr):
		out.append(b ^ pwd_bits[i % len(pwd_bits)])
	return out
# --- DCT Improved/Adaptif ---
def find_complex_blocks(arr, min_var=100):
	h, w = arr.shape
	blocks = []
	for i in range(0, h, 8):
		for j in range(0, w, 8):
			block = arr[i:i+8, j:j+8]
			if block.shape == (8,8):
				if np.var(block) >= min_var:
					blocks.append((i, j))
	return blocks

def encode_dct_adaptif(img_path, message, out_path, min_var=100):
	img = Image.open(img_path).convert('L')
	arr = np.array(img)
	h, w = arr.shape
	arr = arr[:h - h%8, :w - w%8]
	h, w = arr.shape
	# Password support: XOR bitarray
	password = None
	import inspect
	args = inspect.getfullargspec(encode_dct_adaptif).args
	if 'password' in args:
		pass
	if hasattr(encode_dct_adaptif, 'password'):
		password = encode_dct_adaptif.password
	bitarr = str_to_bitarray(message)
	if password:
		bitarr = xor_bitarray(bitarr, password)
	bit_msg = bitarr + [0]*8  # Null terminator
	bit_msg = str_to_bitarray(message)
	bit_msg += [0]*8  # Null terminator
	idx = 0
	arr_stego = arr.copy()
	blocks = find_complex_blocks(arr, min_var)
	for (i, j) in blocks:
		block = arr[i:i+8, j:j+8]
		dct_block = dct2(block)
		flat = dct_block.flatten()
		for k in range(1, 64):
			if idx < len(bit_msg):
				coeff = int(flat[k])
				coeff = (coeff & ~1) | bit_msg[idx]
				flat[k] = coeff
				idx += 1
		dct_block2 = flat.reshape((8,8))
		idct_block = idct2(dct_block2)
		arr_stego[i:i+8, j:j+8] = np.clip(idct_block, 0, 255)
		if idx >= len(bit_msg):
			break
	stego_img = Image.fromarray(arr_stego.astype(np.uint8))
	stego_img.save(out_path)
	print(f"Stego image (adaptif) saved to {out_path}")

def decode_dct_adaptif(stego_path, min_var=100):
	img = Image.open(stego_path).convert('L')
	arr = np.array(img)
	h, w = arr.shape
	arr = arr[:h - h%8, :w - w%8]
	h, w = arr.shape
	password = None
	if hasattr(decode_dct_adaptif, 'password'):
		password = decode_dct_adaptif.password
	bits = []
	blocks = find_complex_blocks(arr, min_var)
	for (i, j) in blocks:
		block = arr[i:i+8, j:j+8]
		dct_block = dct2(block)
		flat = dct_block.flatten()
		for k in range(1, 64):
			bits.append(int(flat[k]) & 1)
			if len(bits) % 8 == 0 and bits[-8:] == [0]*8:
				bit_msg = bits[:-8]
				if password:
					bit_msg = xor_bitarray(bit_msg, password)
				msg = bitarray_to_str(bit_msg)
				return msg
	bit_msg = bits
	if password:
		bit_msg = xor_bitarray(bit_msg, password)
	msg = bitarray_to_str(bit_msg)
	return msg
# --- Analisis Kualitas Stego (PSNR, Histogram, Entropi) ---
def calc_psnr(img1, img2):
	arr1 = np.array(img1, dtype=np.float32)
	arr2 = np.array(img2, dtype=np.float32)
	mse = np.mean((arr1 - arr2) ** 2)
	if mse == 0:
		return float('inf')
	PIXEL_MAX = 255.0
	psnr = 20 * math.log10(PIXEL_MAX / math.sqrt(mse))
	return psnr

def calc_histogram(img):
	arr = np.array(img)
	hist, _ = np.histogram(arr.flatten(), bins=256, range=(0,255))
	return hist

def calc_entropy(img):
	arr = np.array(img)
	hist, _ = np.histogram(arr.flatten(), bins=256, range=(0,255))
	prob = hist / np.sum(hist)
	prob = prob[prob > 0]
	entropy = -np.sum(prob * np.log2(prob))
	return entropy

# DCT Steganography Baseline (Standar)
import numpy as np
from PIL import Image
import cv2
import math

def str_to_bitarray(s):
	return [int(b) for c in s for b in format(ord(c), '08b')]

def bitarray_to_str(arr):
	chars = [chr(int(''.join(str(b) for b in arr[i:i+8]), 2)) for i in range(0, len(arr), 8)]
	return ''.join(chars)

def dct2(block):
	return cv2.dct(block.astype(np.float32))

def idct2(block):
	return cv2.idct(block)

def encode_dct_baseline(img_path, message, out_path, password=None):
	print(f"[ENCODE STANDAR] Pesan asli: {message}")
	if password:
		print(f"[ENCODE STANDAR] Password: {password}")
	bitarr = str_to_bitarray(message)
	print(f"[ENCODE STANDAR] Bit array (pesan sebelum XOR, 48 bit): {bitarr[:48]}")
	print(f"[ENCODE STANDAR] Jumlah bit pesan (termasuk null): {len(bitarr)+8}")
	if password:
		bitarr = xor_bitarray(bitarr, password)
		print(f"[ENCODE STANDAR] Bit array (setelah XOR, 48 bit): {bitarr[:48]}")
	img = Image.open(img_path).convert('L')
	arr = np.array(img)
	h, w = arr.shape
	arr = arr[:h - h%8, :w - w%8]
	h, w = arr.shape
	bit_msg = bitarr + [0]*8  # Null terminator
	idx = 0
	arr_stego = arr.copy()
	total_blocks = 0
	for i in range(0, h, 8):
		for j in range(0, w, 8):
			block = arr[i:i+8, j:j+8]
			dct_block = dct2(block)
			flat = dct_block.flatten()
			for k in range(10, 21):  # hanya k=10..20
				if idx < len(bit_msg):
					coeff = int(flat[k])
					coeff = (coeff & ~1) | bit_msg[idx]
					flat[k] = coeff
					if idx < 8:
						print(f"[ENCODE STANDAR] Blok ({i},{j}) k={k} bit={bit_msg[idx]} after={int(flat[k])}")
					idx += 1
			dct_block2 = flat.reshape((8,8))
			idct_block = idct2(dct_block2)
			arr_stego[i:i+8, j:j+8] = np.clip(idct_block, 0, 255)
			total_blocks += 1
			if idx >= len(bit_msg):
				break
		if idx >= len(bit_msg):
			break
	if idx < len(bit_msg):
		print(f"[ENCODE STANDAR][WARNING] Pesan terlalu panjang, hanya sebagian yang disisipkan!")
	print(f"[ENCODE STANDAR] Total blok 8x8 yang diproses: {total_blocks}")
	stego_img = Image.fromarray(arr_stego.astype(np.uint8))
	stego_img.save(out_path, format='PNG')
	print(f"Stego image saved to {out_path}")

def decode_dct_baseline(stego_path, password=None):
	img = Image.open(stego_path).convert('L')
	arr = np.array(img)
	h, w = arr.shape
	arr = arr[:h - h%8, :w - w%8]
	h, w = arr.shape
	print(f"[DECODE STANDAR] Mulai decode dari: {stego_path}")
	bits = []
	found_null = False
	max_bits = 512
	for i in range(0, h, 8):
		for j in range(0, w, 8):
			block = arr[i:i+8, j:j+8]
			dct_block = dct2(block)
			flat = dct_block.flatten()
			flat_int = np.round(flat).astype(int)
			for k in range(10, 21):
				bit = flat_int[k] & 1
				bits.append(bit)
				if len(bits) <= 8:
					print(f"[DECODE STANDAR] Blok ({i},{j}) k={k} bit={bit} coeff={flat_int[k]}")
				if not password and len(bits) % 8 == 0 and bits[-8:] == [0]*8:
					found_null = True
					bit_msg = bits[:-8]
					print(f"[DECODE STANDAR] Bit array (8 pertama): {bit_msg[:8]}")
					msg = bitarray_to_str(bit_msg)
					print(f"[DECODE STANDAR] Pesan terambil: {msg}")
					return msg
				if len(bits) >= max_bits:
					break
			if len(bits) >= max_bits:
				break
		if len(bits) >= max_bits:
			break
	# Jika pakai password, ambil semua bit, XOR, lalu cari null-terminator setelah dekripsi
	if password:
		print(f"[DECODE STANDAR] Password: {password}")
	bit_msg = xor_bitarray(bits, password)
	print(f"[DECODE STANDAR] 48 bit pertama hasil ekstraksi (setelah XOR): {bit_msg[:48]}")
	# Cari null-terminator
	for i in range(0, len(bit_msg)-7, 8):
		if bit_msg[i:i+8] == [0]*8:
			msg = bitarray_to_str(bit_msg[:i])
			print(f"[DECODE STANDAR] Pesan terambil: {msg}")
			return msg
	msg = bitarray_to_str(bit_msg)
	print(f"[DECODE STANDAR] Pesan terambil (tanpa null): {msg}")
	return msg
	# Jika tidak ada password dan tidak ketemu null, tetap kembalikan semua
	if not found_null:
		bit_msg = bits
		print(f"[DECODE STANDAR] Bit array (no null): {bits}")
		msg = bitarray_to_str(bit_msg)
		print(f"[DECODE STANDAR] Pesan terambil: {msg}")
		return msg
	bit_msg = bits
	print(f"[DECODE STANDAR] Bit array (no null): {bits}")
	if password:
		print(f"[DECODE STANDAR] Password: {password}")
		bit_msg = xor_bitarray(bit_msg, password)
		print(f"[DECODE STANDAR] Bit array setelah XOR: {bit_msg}")
	msg = bitarray_to_str(bit_msg)
	print(f"[DECODE STANDAR] Pesan terambil: {msg}")
	return msg

# Contoh penggunaan (CLI sederhana)
if __name__ == "__main__":

	# --- GUI TKINTER ---

	import tkinter as tk
	from tkinter import filedialog, messagebox, ttk


	def gui_main():
		root = tk.Tk()
		root.title("DCT Steganography")
		root.geometry("600x600")
		style = ttk.Style(root)
		style.theme_use('clam')
		style.configure('TNotebook.Tab', font=('Segoe UI', 11, 'bold'))
		style.configure('TButton', font=('Segoe UI', 10))
		style.configure('TLabel', font=('Segoe UI', 10))

		notebook = ttk.Notebook(root)
		notebook.pack(fill='both', expand=True, padx=10, pady=10)

		# --- Standar ---
		frame_standar = ttk.Frame(notebook)
		notebook.add(frame_standar, text='Standar')
		tab_encode_std = ttk.Frame(frame_standar)
		tab_decode_std = ttk.Frame(frame_standar)
		tab_encode_std.pack(fill='both', expand=True)
		tab_decode_std.pack(fill='both', expand=True)

		# --- Adaptif ---
		frame_adaptif = ttk.Frame(notebook)
		notebook.add(frame_adaptif, text='Adaptif')
		tab_encode_adp = ttk.Frame(frame_adaptif)
		tab_decode_adp = ttk.Frame(frame_adaptif)
		tab_encode_adp.pack(fill='both', expand=True)
		tab_decode_adp.pack(fill='both', expand=True)

		# --- Analisis ---
		frame_analisis = ttk.Frame(notebook)
		notebook.add(frame_analisis, text='Analisis')

		# State vars

		std_img_in = tk.StringVar()
		std_msg = tk.StringVar()
		std_pwd = tk.StringVar()
		std_result = tk.StringVar()

		std_img_decode = tk.StringVar()
		std_pwd_decode = tk.StringVar()
		std_result_decode = tk.StringVar()

		adp_img_in = tk.StringVar()
		adp_msg = tk.StringVar()
		adp_pwd = tk.StringVar()
		adp_var = tk.StringVar(value="100")
		adp_result = tk.StringVar()

		adp_img_decode = tk.StringVar()
		adp_pwd_decode = tk.StringVar()
		adp_var_decode = tk.StringVar(value="100")
		adp_result_decode = tk.StringVar()

		ana_img_ori = tk.StringVar()
		ana_img_stego = tk.StringVar()
		ana_result = tk.StringVar()

		def choose_file(var, title):
			path = filedialog.askopenfilename(title=title, filetypes=[('Image Files', '*.png;*.jpg;*.jpeg;*.bmp')])
			if path:
				var.set(path)

		import os
		def auto_output_path(input_path, mode='standar'):
			if not input_path:
				return ''
			base, ext = os.path.splitext(input_path)
			if mode == 'standar':
				return base + '_stego.png'
			else:
				return base + '_stego_adaptif.png'


		# --- Standar Encode ---
		ttk.Label(tab_encode_std, text="Encode Standar", font=("Segoe UI", 13, "bold")).pack(pady=8)
		ttk.Label(tab_encode_std, text="Gambar Asli").pack()
		ttk.Entry(tab_encode_std, textvariable=std_img_in, width=50).pack()
		ttk.Button(tab_encode_std, text="Pilih Gambar", command=lambda: choose_file(std_img_in, "Pilih gambar asli")).pack(pady=2)
		ttk.Label(tab_encode_std, text="Pesan").pack()
		ttk.Entry(tab_encode_std, textvariable=std_msg, width=50).pack(pady=2)
		ttk.Label(tab_encode_std, text="Password (opsional)").pack()
		ttk.Entry(tab_encode_std, textvariable=std_pwd, width=50, show='*').pack(pady=2)
		def encode_standar_action():
			out_path = auto_output_path(std_img_in.get(), 'standar')
			encode_dct_baseline(std_img_in.get(), std_msg.get(), out_path, std_pwd.get())
			std_result.set(f"Stego image saved: {out_path}")
		ttk.Button(tab_encode_std, text="Encode", command=encode_standar_action, width=20).pack(pady=6)
		ttk.Label(tab_encode_std, textvariable=std_result, foreground='green').pack(pady=2)

		# --- Standar Decode ---
		ttk.Label(tab_decode_std, text="Decode Standar", font=("Segoe UI", 13, "bold")).pack(pady=8)
		ttk.Label(tab_decode_std, text="Gambar Stego").pack()
		ttk.Entry(tab_decode_std, textvariable=std_img_decode, width=50).pack()
		ttk.Button(tab_decode_std, text="Pilih Gambar", command=lambda: choose_file(std_img_decode, "Pilih gambar stego")).pack(pady=2)
		ttk.Label(tab_decode_std, text="Password (opsional)").pack()
		ttk.Entry(tab_decode_std, textvariable=std_pwd_decode, width=50, show='*').pack(pady=2)
		def decode_standar_action():
			msg = decode_dct_baseline(std_img_decode.get(), std_pwd_decode.get())
			if not msg:
				std_result_decode.set("Pesan: (tidak ditemukan atau salah password)")
			else:
				std_result_decode.set(f"Pesan: {msg}")
		ttk.Button(tab_decode_std, text="Decode", command=decode_standar_action, width=20).pack(pady=6)
		ttk.Label(tab_decode_std, textvariable=std_result_decode, foreground='blue').pack(pady=2)


		# --- Adaptif Encode ---
		ttk.Label(tab_encode_adp, text="Encode Adaptif", font=("Segoe UI", 13, "bold")).pack(pady=8)
		ttk.Label(tab_encode_adp, text="Gambar Asli").pack()
		ttk.Entry(tab_encode_adp, textvariable=adp_img_in, width=50).pack()
		ttk.Button(tab_encode_adp, text="Pilih Gambar", command=lambda: choose_file(adp_img_in, "Pilih gambar asli")).pack(pady=2)
		ttk.Label(tab_encode_adp, text="Pesan").pack()
		ttk.Entry(tab_encode_adp, textvariable=adp_msg, width=50).pack(pady=2)
		ttk.Label(tab_encode_adp, text="Password (opsional)").pack()
		ttk.Entry(tab_encode_adp, textvariable=adp_pwd, width=50, show='*').pack(pady=2)
		ttk.Label(tab_encode_adp, text="Min. Variansi Blok").pack()
		ttk.Entry(tab_encode_adp, textvariable=adp_var, width=10).pack(pady=2)
		def encode_adaptif_action():
			out_path = auto_output_path(adp_img_in.get(), 'adaptif')
			encode_dct_adaptif(adp_img_in.get(), adp_msg.get(), out_path, int(adp_var.get()), adp_pwd.get())
			adp_result.set(f"Stego image saved: {out_path}")
		ttk.Button(tab_encode_adp, text="Encode", command=encode_adaptif_action, width=20).pack(pady=6)
		ttk.Label(tab_encode_adp, textvariable=adp_result, foreground='green').pack(pady=2)

		# --- Adaptif Decode ---
		ttk.Label(tab_decode_adp, text="Decode Adaptif", font=("Segoe UI", 13, "bold")).pack(pady=8)
		ttk.Label(tab_decode_adp, text="Gambar Stego").pack()
		ttk.Entry(tab_decode_adp, textvariable=adp_img_decode, width=50).pack()
		ttk.Button(tab_decode_adp, text="Pilih Gambar", command=lambda: choose_file(adp_img_decode, "Pilih gambar stego")).pack(pady=2)
		ttk.Label(tab_decode_adp, text="Password (opsional)").pack()
		ttk.Entry(tab_decode_adp, textvariable=adp_pwd_decode, width=50, show='*').pack(pady=2)
		ttk.Label(tab_decode_adp, text="Min. Variansi Blok").pack()
		ttk.Entry(tab_decode_adp, textvariable=adp_var_decode, width=10).pack(pady=2)
		def decode_adaptif_action():
			try:
				mv = int(adp_var_decode.get())
			except:
				mv = 100
			msg = decode_dct_adaptif(adp_img_decode.get(), mv, adp_pwd_decode.get())
			if not msg:
				adp_result_decode.set("Pesan: (tidak ditemukan atau salah password)")
			else:
				adp_result_decode.set(f"Pesan: {msg}")
		ttk.Button(tab_decode_adp, text="Decode", command=decode_adaptif_action, width=20).pack(pady=6)
		ttk.Label(tab_decode_adp, textvariable=adp_result_decode, foreground='blue').pack(pady=2)

		# --- Analisis ---
		ttk.Label(frame_analisis, text="Analisis PSNR, Histogram, Entropi", font=("Segoe UI", 13, "bold")).pack(pady=8)
		ttk.Label(frame_analisis, text="Gambar Asli").pack()
		ttk.Entry(frame_analisis, textvariable=ana_img_ori, width=50).pack()
		ttk.Button(frame_analisis, text="Pilih Gambar Asli", command=lambda: choose_file(ana_img_ori, "Pilih gambar asli")).pack(pady=2)
		ttk.Label(frame_analisis, text="Gambar Stego").pack()
		ttk.Entry(frame_analisis, textvariable=ana_img_stego, width=50).pack()
		ttk.Button(frame_analisis, text="Pilih Gambar Stego", command=lambda: choose_file(ana_img_stego, "Pilih gambar stego")).pack(pady=2)
		ttk.Button(frame_analisis, text="Analisis", command=lambda: ana_result.set(analisis_psnr_hist(ana_img_ori.get(), ana_img_stego.get())), width=20).pack(pady=8)
		ttk.Label(frame_analisis, textvariable=ana_result, foreground='purple', wraplength=500, justify='left').pack(pady=2)

		def analisis_psnr_hist(img_ori, img_stego):
			if not img_ori or not img_stego:
				return "Pilih kedua gambar."
			im1 = Image.open(img_ori).convert('L')
			im2 = Image.open(img_stego).convert('L')
			psnr = calc_psnr(im1, im2)
			ent1 = calc_entropy(im1)
			ent2 = calc_entropy(im2)
			hist1 = calc_histogram(im1)
			hist2 = calc_histogram(im2)
			return f"PSNR: {psnr:.2f} dB\nEntropi Asli: {ent1:.4f} | Stego: {ent2:.4f}\nHist Asli: {hist1[:10]}\nHist Stego: {hist2[:10]}"

		root.mainloop()

	if __name__ == "__main__":
		gui_main()

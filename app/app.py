import streamlit as st
from PIL import Image
import os
from pinata import upload_to_pinata, get_pinata_content
from interact import run_js_script
import tempfile
import requests

from dotenv import load_dotenv
load_dotenv()

CONTRACT_ADDRESS = os.getenv('CONTRACT_ADDRESS')


def validate_input(title, artist):
    if len(title) < 3 or len(title) > 50:
        return False, "Title must be between 3 and 50 characters"
    if len(artist) < 3 or len(artist) > 30:
        return False, "Artist name must be between 3 and 30 characters"
    return True, ""


def get_nft_collection():
    import json
    result = run_js_script('deployment/getTokenURIs.js')
    try:
        uris_string = result.replace("Token URIs: ", "").replace("'", '"')
        uris = json.loads(uris_string)
        valid_nfts = []
        for uri in uris:
            try:
                metadata, image_url = get_pinata_content(uri)
                if 'title' not in metadata or 'artist' not in metadata:
                    continue
                response = requests.head(image_url)
                if not response.headers.get('content-type', '').startswith('image/'):
                    continue
                valid_nfts.append({
                    'title': metadata['title'],
                    'artist': metadata['artist'],
                    'image_url': image_url
                })
            except Exception as e:
                print(f"Error processing NFT {uri}: {str(e)}")
        return valid_nfts
    except Exception as e:
        print(f"Error processing result: {str(e)}")
        return []


def check_image(image_file):
    MAX_SIZE = 5 * 1024 * 1024
    if image_file.size > MAX_SIZE:
        return False, "Imagen demasiado grande. Máximo 5MB"
    try:
        Image.open(image_file)
        return True, "Imagen válida"
    except:
        return False, "Archivo no es una imagen válida"


def do_mint(path, title, artist):
    try:
        metadata = {"title": title, "artist": artist}
        metadata_hash = upload_to_pinata(path, metadata)
        ipfs_uri = f"ipfs://{metadata_hash}"
        run_js_script('mint/mint.js', ipfs_uri)
        return True, "✅ NFT minted successfully!"
    except Exception as e:
        return False, f"Error minting NFT: {str(e)}"
    finally:
        if os.path.exists(path):
            os.unlink(path)


def main():
    st.set_page_config(page_title="Tokenizer Art 42", page_icon="🚀", layout="centered")

    for key, val in {
        'tmp_path': None,
        'gen_img_path': None,
        'generating': False,
        'last_file_id': None,
        'form_key': 0,
    }.items():
        if key not in st.session_state:
            st.session_state[key] = val

    # minting siempre False al inicio del render — si el WebSocket se cayó
    # durante el spinner, esto lo desbloquea en el siguiente render
    st.session_state.minting = False

    st.title("TOKENIZER ART 42")
    st.write("Powered by Polygon")

    tab1, tab2 = st.tabs(["Mint", "Collection"])

    with tab1:
        st.header("Create your NFT")

        fk = st.session_state.form_key

        title  = st.text_input("Title",  key=f"title_{fk}")
        artist = st.text_input("Artist", key=f"artist_{fk}")

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Upload Image")
            uploaded_file = st.file_uploader(
                "Choose an image",
                type=['png', 'jpg', 'jpeg', 'webp'],
                key=f"uploader_{fk}"
            )
            if uploaded_file is not None:
                valid, msg = check_image(uploaded_file)
                if valid:
                    st.image(uploaded_file)
                    file_id = uploaded_file.file_id
                    if st.session_state.last_file_id != file_id:
                        if st.session_state.tmp_path and os.path.exists(st.session_state.tmp_path):
                            os.unlink(st.session_state.tmp_path)
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.webp') as tmp_file:
                            tmp_file.write(uploaded_file.getvalue())
                            st.session_state.tmp_path = tmp_file.name
                        st.session_state.last_file_id = file_id
                        st.session_state.gen_img_path = None
                else:
                    st.error(msg)

        with col2:
            st.subheader("Generate Image")
            prompt = st.text_input("Enter your prompt for image generation", key=f"prompt_{fk}")
            col2_buttons = st.columns([1, 1])

            with col2_buttons[0]:
                if st.button("Generate", disabled=st.session_state.generating):
                    if not prompt:
                        st.error("Please enter a prompt")
                    else:
                        st.session_state.generating = True
                        from generative import generate_image
                        with st.spinner('Generating image...'):
                            result = generate_image(prompt)
                            if result:
                                st.session_state.gen_img_path = result
                                st.session_state.tmp_path = None
                            else:
                                st.error("Sorry. Free quota exceeded. Please upload an image.")
                        st.session_state.generating = False

            with col2_buttons[1]:
                if st.button("Clear Image"):
                    st.session_state.gen_img_path = None
                    st.rerun()

            if st.session_state.gen_img_path:
                st.image(st.session_state.gen_img_path)

        st.write("")

        col_mint, col_clear = st.columns([3, 1])

        with col_mint:
            if st.button("Mint NFT", disabled=st.session_state.minting, use_container_width=True):
                valid, msg = validate_input(title, artist)
                if not valid:
                    st.error(msg)
                elif not st.session_state.tmp_path and not st.session_state.gen_img_path:
                    st.error("Please upload or generate an image")
                else:
                    st.session_state.minting = True
                    path = st.session_state.tmp_path or st.session_state.gen_img_path
                    with st.spinner('Minting NFT... (puede tardar ~30s)'):
                        success, result_msg = do_mint(path, title, artist)
                    st.session_state.minting = False
                    if success:
                        st.success(result_msg)
                        st.session_state.tmp_path = None
                        st.session_state.gen_img_path = None
                        st.session_state.last_file_id = None
                    else:
                        st.error(result_msg)

        with col_clear:
            if st.button("🗑️ Clear", use_container_width=True):
                if st.session_state.tmp_path and os.path.exists(st.session_state.tmp_path):
                    os.unlink(st.session_state.tmp_path)
                st.session_state.tmp_path = None
                st.session_state.gen_img_path = None
                st.session_state.last_file_id = None
                st.session_state.form_key += 1
                st.rerun()

    with tab2:
        st.header("Minted NFTs Showcase")
        explorer_url = f"https://amoy.polygonscan.com/address/{CONTRACT_ADDRESS}"
        st.markdown(f"[View Contract]({explorer_url}) 🔍")
        st.write("Powered by Polygon Amoy Block Explorer")

        if st.button("Get Collection"):
            with st.spinner('Calling blockchain...'):
                nfts = get_nft_collection()
                if not nfts:
                    st.warning("No valid NFTs found in the collection")
                else:
                    cols = st.columns(3)
                    for idx, nft in enumerate(nfts):
                        with cols[idx % 3]:
                            st.image(nft['image_url'])
                            st.write(f"**{nft['title']}**")
                            st.write(f"*By: {nft['artist']}*")


if __name__ == "__main__":
    main()
import os
import pandas as pd
import streamlit as st
import requests 



BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


st.set_page_config(page_title="OpenAlex Parser", page_icon=":bar_chart:", layout="wide")
st.title("OpenAlex Parser")

SEARCH_KEYS = [
    'author_option', 'paper_option',
    'author_name', 'author_orcid', 'paper_title', 'paper_doi'
]



def to_step1():
    st.session_state.step = 1
    for k in SEARCH_KEYS:
        st.session_state.pop(k, None)


def to_step2():
    st.session_state.step = 2
    for k in ['author_name', 'author_orcid', 'paper_title', 'paper_doi']:
        st.session_state.pop(k, None)


def back_to_start():
    st.session_state.step = 0
    st.session_state.pop('option', None)
    st.session_state.pop('search_results', None)


if 'step' not in st.session_state:
    st.session_state.step = 0


IDENTIFIER_MAP = {"Name": "name", "ORCID": "orcid", "Title": "title", "DOI": "doi"}


def _send_search(entity_type: str, identifier_type: str, query: str):
    with st.spinner("Searching..."):
        payload = {
            "entity_type": entity_type,
            "identifier_type": identifier_type,
            "query": query,
        }
        try:
            response = requests.post(f"{BACKEND_URL}/search", json=payload, timeout=120)
            response.raise_for_status()
            st.session_state.search_results = response.json()
        except requests.HTTPError:
            detail = response.json().get("detail", response.text)
            st.error(f"Search failed: {detail}")
        except requests.RequestException as exc:
            st.error(f"Could not reach backend at {BACKEND_URL}: {exc}")


def _display_results():
    if 'search_results' not in st.session_state:
        return

    results = st.session_state.search_results
    if not results.get('results'):
        st.warning("No results found.")
        return
     
    entity_type = results['entity_type']
    total = results.get('count', len(results['results']))
    shown = len(results['results'])
    if total > shown:
        st.success(f"Found {total} results for {entity_type} (showing {shown})")
    else:
        st.success(f"Found {total} results for {entity_type}")

    if entity_type == 'author':
        columns = ['openalex_id', 'display_name', 'orcid', 'works_count', 
                    'cited_by_count', 'h_index', 'i10_index', 'institutions', 
                    'openalex_url', 'works_api_url'
                    ]
    else:
        columns = ['openalex_id', 'title', 'doi', 'publication_year', 
                    'publication_date', 'type', 'cited_by_count', 'authors', 
                    'source', 'is_oa', 'oa_status', 'landing_page_url', 'pdf_url', 
                    'openalex_url'
                    ]



    rows = []
    for item in results['results']:
        row = []
        for column in columns:
            row.append(item.get(column))
        rows.append(row)
    
    st.markdown('---')
    st.write('Search results:')
    df = pd.DataFrame(rows, columns=columns)
    st.dataframe(df, width='stretch')

    csv_report = df.to_csv(index=False)
    st.download_button(
        label='Download CSV',
        data=csv_report,
        file_name='search_results.csv',
        mime='text/csv'
    )


st.write('What do you want to find?')

option = st.selectbox(
    'What do you want to find?',
    ['— choose —', 'Author', 'Paper'],
    index=0,
    key='option',
    on_change=to_step1,
    label_visibility='collapsed'
)


if st.session_state.option != '— choose —' and st.session_state.step >= 1:
    st.markdown('---')
    st.write(f'You have chosen to search for **{st.session_state.option}**')
    if st.button('Back to start'):
        back_to_start()
        st.rerun()


    if st.session_state.option == 'Author':
        author_option = st.selectbox(
            'What do you want to search by?',
            ['— choose —', 'Name', 'ORCID'],
            index=0,
            key='author_option',
            on_change=to_step2
        )

        if st.session_state.author_option != '— choose —' and st.session_state.step >= 2:
            if st.session_state.author_option == 'Name':
                st.text_input('Enter author name', key='author_name')
            elif st.session_state.author_option == 'ORCID':
                st.text_input('Enter author ORCID', key='author_orcid')

            if st.button('Search', key='search_author'):
                identifier = IDENTIFIER_MAP[st.session_state.author_option]
                value = st.session_state.get(
                    "author_name" if identifier == "name" else "author_orcid", ""
                ).strip()
                if not value:
                    st.warning("Please enter a value first.")
                else:
                    _send_search("author", identifier, query=value)

            _display_results()


    if st.session_state.option == 'Paper':
        paper_option = st.selectbox(
            'What do you want to search by?',
            ['— choose —', 'Title', 'DOI'],
            index=0,
            key='paper_option',
            on_change=to_step2
        )

        if st.session_state.paper_option != '— choose —' and st.session_state.step >= 2:
            if st.session_state.paper_option == 'Title':
                st.text_input('Enter paper title', key='paper_title')
            elif st.session_state.paper_option == 'DOI':
                st.text_input('Enter paper DOI', key='paper_doi')

            if st.button('Search', key='search_paper'):
                identifier = IDENTIFIER_MAP[st.session_state.paper_option]
                value = st.session_state.get(
                    "paper_title" if identifier == "title" else "paper_doi", ""
                ).strip()
                if not value:
                    st.warning("Please enter a value first.")
                else:
                    _send_search("paper", identifier, query=value)
            _display_results()


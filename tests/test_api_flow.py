def test_login_create_food_and_lookup_by_barcode(client, admin_token):
    headers = {'Authorization': f'Bearer {admin_token}'}
    create_response = client.post(
        '/admin/foods',
        headers=headers,
        json={
            'name': 'Protein Yogurt',
            'brand_name': 'Fit Brand',
            'category_name': 'Dairy',
            'calories': 120,
            'protein': 15,
            'carbs': 8,
            'fat': 2,
            'is_generic': False,
            'is_branded': True,
            'barcodes': ['3017620422003'],
            'aliases': ['Yogurt proteico'],
        },
    )
    assert create_response.status_code == 200
    created = create_response.json()['data']
    assert created['name'] == 'Protein Yogurt'

    lookup_response = client.get('/foods/barcode/3017620422003')
    assert lookup_response.status_code == 200
    found = lookup_response.json()['data']
    assert found['id'] == created['id']
    assert found['barcodes'][0]['barcode'] == '3017620422003'


def test_search_and_filter(client, admin_token):
    headers = {'Authorization': f'Bearer {admin_token}'}
    client.post('/admin/foods', headers=headers, json={'name': 'Banana Chips', 'category_name': 'Snacks', 'calories': 520, 'carbs': 58, 'fat': 33, 'is_generic': False, 'is_branded': True})
    client.post('/admin/foods', headers=headers, json={'name': 'Banana', 'category_name': 'Fruits', 'calories': 89, 'carbs': 23, 'fat': 0.3, 'is_generic': True, 'is_branded': False})

    search_response = client.get('/foods/search', params={'q': 'banana'})
    assert search_response.status_code == 200
    assert search_response.json()['meta']['total'] >= 2

    filter_response = client.get('/foods/filter', params={'max_calories': 100, 'is_generic': True})
    assert filter_response.status_code == 200
    foods = filter_response.json()['data']
    assert len(foods) == 1
    assert foods[0]['name'] == 'Banana'

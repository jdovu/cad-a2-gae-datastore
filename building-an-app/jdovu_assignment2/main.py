import datetime
from flask import Flask, render_template, request
from google.cloud import datastore

BUSINESSES = '/businesses'
REVIEWS = '/reviews'
USERS = '/users'
ERR_400 = 'The request body is missing at least one of the required attributes'
ERR_404 = 'No business with this business_id exists'
ERR_404_review = 'No review with this review_id exists'


app = Flask(__name__)
client = datastore.Client()

## Landing Page
@app.route('/')
def root():
    return {'message': 'Business Reviews API is running'}, 200

## Create a Business
@app.route(BUSINESSES, methods=['POST'])
def post_business():
    content = request.get_json()

    required = ['owner_id', 'name', 'street_address', 'city', 'state', 'zip_code']
    missing = [field for field in required if field not in content]
    if missing:
        return {"Error": ERR_400}, 400
    
    empty = [field for field in required if isinstance(content[field], str) and not content[field].strip()]
    if empty:
        return {"Error": ERR_400}, 400
    
    new_key = client.key('businesses')
    new_business = datastore.Entity(key=new_key)
    new_business.update({
        'owner_id' : content['owner_id'],
        'name' : content['name'],
        'street_address' : content['street_address'],
        'city' : content['city'],
        'state' : content['state'],
        'zip_code' : content['zip_code']
    })
    client.put(new_business)
    new_business['id'] = new_business.key.id
    return (new_business, 201)


## Get a Business
@app.route(BUSINESSES + '/<int:business_id>')
def get_business(business_id):
    key = client.key('businesses', business_id)
    business = client.get(key)

    if business is None:
        return {'Error': ERR_404}, 404
    
    business['id'] = business.key.id
    return (business, 200)


## List all Businesses
@app.route(BUSINESSES)
def get_businesses():
    query = client.query(kind='businesses')
    results = list(query.fetch())

    businesses = []
    for business in results:
        item = dict(business)
        item['id'] = business.key.id
        businesses.append(item)
    return (businesses, 200)


## Edit a Business
@app.route(BUSINESSES + '/<int:business_id>', methods=['PUT'])
def update_business(business_id):
    key = client.key('businesses', business_id)
    business = client.get(key)

    if business is None:
        return {'Error': ERR_404}, 404
    
    content = request.get_json()

    required = ['owner_id', 'name', 'street_address', 'city', 'state', 'zip_code']
    missing = [field for field in required if field not in content]
    if missing:
        return {"Error": ERR_400}, 400
    
    empty = [field for field in required if isinstance(content[field], str) and not content[field].strip()]
    if empty:
        return {"Error": ERR_400}, 400
    
    business.update({
        'owner_id' : content['owner_id'],
        'name' : content['name'],
        'street_address' : content['street_address'],
        'city' : content['city'],
        'state' : content['state'],
        'zip_code' : content['zip_code']
    })
    client.put(business)
    business['id'] = business.key.id
    return (business, 200)


## Delete a Business
@app.route(BUSINESSES + '/<int:business_id>', methods=['DELETE'])
def delete_business(business_id):
    key = client.key('businesses', business_id)
    business = client.get(key)

    if business is None:
        return {'Error': ERR_404}, 404
    
    query = client.query(kind='reviews')
    query.add_filter("business_id", "=", business_id)
    results = list(query.fetch())

    for review in results:
        client.delete(review.key)

    client.delete(key)
    return ("", 204)


## Get all Businesses for an Owner
@app.route('/owners/<int:owner_id>' + BUSINESSES)
def get_owner_businesses(owner_id):
    query = client.query(kind='businesses')
    query.add_filter("owner_id", "=", owner_id)
    results = list(query.fetch())

    businesses = []
    for business in results:
        item = dict(business)
        item['id'] = business.key.id
        businesses.append(item)
    return (businesses, 200)

## Create a Review
@app.route(REVIEWS, methods=['POST'])
def post_review():
    content = request.get_json()
    business_id = content['business_id']
    user_id = content['user_id']

    buisness_key = client.key('businesses', business_id)
    business = client.get(buisness_key)

    if business is None:
        return {'Error': ERR_404}, 404
    
    required = ['user_id', 'business_id', 'stars']
    missing = [field for field in required if field not in content]
    if missing:
        return {"Error": ERR_400}, 400
    
    empty = [field for field in required if isinstance(content[field], str) and not content[field].strip()]
    if empty:
        return {"Error": ERR_400}, 400
    
    query = client.query(kind='reviews')
    query.add_filter('user_id', '=', user_id)
    query.add_filter('business_id', '=', business_id)
    existing = list(query.fetch(limit=1))

    if existing:
        return {'Error': 'You have already submitted a review for this business. You can update your previous review, or delete it and submit a new review'}, 409


    
    new_key = client.key('reviews')
    new_review = datastore.Entity(key=new_key)
    new_review.update({
        'user_id' : content['user_id'],
        'business_id' : content['business_id'],
        'stars' : content['stars'],
        'review_text' : content.get('review_text', '')
    })

    client.put(new_review)
    new_review['id'] = new_review.key.id
    return (new_review, 201)


## Get a Review
@app.route(REVIEWS + '/<int:review_id>')
def get_review(review_id):
    key = client.key('reviews', review_id)
    review = client.get(key)

    if review is None:
        return {'Error': ERR_404_review}, 404
    
    review['id'] = review.key.id
    return (review, 200)


# Update a Review
@app.route(REVIEWS + '/<int:review_id>', methods=['PUT'])
def update_review(review_id):
    key = client.key('reviews', review_id)
    review = client.get(key)

    if review is None:
        return {'Error': ERR_404_review}, 404
    
    content = request.get_json()

    if 'stars' not in content or content['stars'] is None or content['stars'] == "":
        return {"Error": ERR_400}, 400

    allowed = ['user_id', 'business_id', 'stars', 'review_text']
    provided = [f for f in allowed if f in content]

    for f in provided:
        review[f] = content[f]

    client.put(review)
    review['id'] = review.key.id
    return (review, 200)


## Delete a Review
@app.route(REVIEWS + '/<int:review_id>', methods=['DELETE'])
def delete_review(review_id):
    key = client.key('reviews', review_id)
    review = client.get(key)

    if review is None:
        return {'Error': ERR_404_review}, 404
    
    client.delete(key)
    return ("", 204)


## Get all Reviews for a User
@app.route(USERS + '/<int:user_id>' + REVIEWS)
def get_user_reviews(user_id):
    query = client.query(kind='reviews')
    query.add_filter("user_id", "=", user_id)
    results = list(query.fetch())

    reviews = []
    for review in results:
        item = dict(review)
        item['id'] = review.key.id
        reviews.append(item)
    return (reviews, 200)



if __name__ == '__main__':
    # This is used when running locally only. When deploying to Google App
    # Engine, a webserver process such as Gunicorn will serve the app. This
    # can be configured by adding an `entrypoint` to app.yaml.
    # Flask's development server will automatically serve static files in
    # the 'static' directory. See:
    # http://flask.pocoo.org/docs/1.0/quickstart/#static-files. Once deployed,
    # App Engine itself will serve those files as configured in app.yaml.
    app.run(host='127.0.0.1', port=8080, debug=True)
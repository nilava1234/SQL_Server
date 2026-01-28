from __future__ import print_function
import boto3
import json
import sys
import argparse
import decimal
import re
import pprint

# Note - Do not change the class name and constructor
# You are free to add any functions to this class without changing the specifications mentioned below.
class DynamoDBHandler:

    def __init__(self, region):
        self.client = boto3.client('dynamodb')
        self.resource = boto3.resource('dynamodb', region_name=region)
        
    def create_and_load_data(self, tableName, fileName):
        if tableName is None:
            tableName = "Movies"
        
        try:
            movie_table = self.client.list_tables()['TableNames']

            #create table if doesnt exit
            if tableName not in movie_table:
                print(f"Creating Table: {tableName}")
                new_table = self.resource.create_table(
                    TableName=tableName,
                    KeySchema=[
                        {'AttributeName': 'year', 
                            'KeyType': 'HASH'},
                        {'AttributeName': 'title', 
                            'KeyType': 'RANGE'}  # Sort key
                    ],
                    AttributeDefinitions=[
                        {'AttributeName': 'year', 
                            'AttributeType': 'N'},
                        {'AttributeName': 'title', 
                            'AttributeType': 'S'}
                    ],
                    ProvisionedThroughput=
                    {'ReadCapacityUnits': 5, 
                        'WriteCapacityUnits': 5}
                )
                new_table.wait_until_exists()
            else:
                print(f"Table {tableName} Found")
            #open table and file and upload data
            with open(fileName) as json_file:
                table = self.resource.Table(tableName)
                movies = json.load(json_file, parse_float = decimal.Decimal)
                for movie in movies:
                    year = int(movie['year'])
                    title = movie['title']
                    info = movie['info']
                    table.put_item(
                    Item={
                        'year': year,
                        'title': title,
                        'info': info,
                        }
                    )
            return f"Table {tableName} has been modified with data from {fileName}"
        except Exception as e:
            return f"Table Modification Failed:\n {e}"
    
    
    def insert_movie(self, tableName, title, year, directors, actors, release_date, rating):
        if tableName is None:
            tableName = "Movies"
        try:
            rating = decimal.Decimal(str(rating))
            table = self.resource.Table(tableName)
            print("Adding movie:", year, title)
            table.put_item(
                        Item={
                            'year': year,
                            'title': title,
                            'info': {
                                'directors' : directors,
                                'release_date' : release_date,
                                'rating' : rating,
                                'actors' : actors
                            },
                            }
                        )
            return f"Insert Movie: {title} succesful"
        except Exception as e:
            return f"Insert Movie Failed:\n {e}"

    def delete_movie(self, tableName, title):
        if tableName is None:
            tableName = "Movies"
        
        try:
            table = self.resource.Table(tableName)
            scan = table.scan()
            items = scan['Items']
            
            deleted = False
            for item in items:
                if item['title'].lower() == title.lower():
                    table.delete_item(
                        Key={'year': item['year'], 'title': item['title']}
                    )
                    deleted = True
            
            if deleted:
                return f"Movie {title} successfully deleted."
            else:
                return f"Movie {title} does not exist."
        
        except Exception as e:
            return f"Movie {title} could not be deleted - {e}"

    def update_movie(self, tableName, year, title, directors, actors, release_date, rating):
        if tableName is None:
            tableName = "Movies"

        try:
            rating = decimal.Decimal(str(rating))
            table = self.resource.Table(tableName)
            response = table.get_item(
                Key={'year': year, 'title': title}
            )

            if 'Item' not in response:
                return f"Movie {title} and {year} does not exist."

            update_expression = "set info.directors=:d, info.actors=:a, info.release_date=:r, info.rating=:rat"
            expression_values = {
                ':d': directors,
                ':a': actors,
                ':r': release_date,
                ':rat': rating
            }

            table.update_item(
                Key={'year': year, 'title': title},
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_values
            )
            return f"Movie {title} successfully updated."

        except Exception as e:
            return f"Movie {title} could not be updated - {e}"

    def search_movie_actor(self, tableName, actor):
        if tableName is None:
            tableName = "Movies"

        try:
            table = self.resource.Table(tableName)
            scan = table.scan()
            movies = []

            for item in scan['Items']:
                if 'actors' in item['info'] and actor.lower() in [a.lower() for a in item['info']['actors']]:
                    movies.append({
                        "title": item['title'],
                        "year": item['year'],
                        "actors": item['info']['actors']
                    })

            if movies:
                result = {"info": movies}
                pprint.pprint(result)
                return "Done"
            else:
                return f"No movies found for {actor}."
        except Exception as e:
            return f"Error searching for movies: {e}"
        
    def search_movie_actor_director(self, tableName, actor, director):
        if tableName is None:
            tableName = "Movies"

        try:
            table = self.resource.Table(tableName)
            scan = table.scan()
            movies = []

            for item in scan['Items']:
                if ('actors' in item['info'] and 'directors' in item['info'] and
                    actor.lower() in [a.lower() for a in item['info']['actors']] and
                    director.lower() in [d.lower() for d in item['info']['directors']]):
                    movies.append({
                        "title": item['title'],
                        "year": item['year'],
                        "actors": item['info']['actors'],
                        "directors": item['info']['directors']
                    })

            if movies:
                result = {"info": movies}
                pprint.pprint(result)
                return result
            else:
                return f"No movies found for actor {actor} and director {director}."
        except Exception as e:
            return f"Error searching for movies: {e}"
        
    def print_stats(self, tableName, highest_rating=True):
        if tableName is None:
            tableName = "Movies"

        try:
            table = self.resource.Table(tableName)
            scan = table.scan()
            movies = scan['Items']

            if not movies:
                return "No movies found."

            movies = [m for m in movies if 'rating' in m['info']]

            if not movies:
                return "No movies with ratings found."

            if highest_rating:
                max_rating = max(m['info']['rating'] for m in movies)
                best_movies = [m for m in movies if m['info']['rating'] == max_rating]
                label = "highest"
            else:
                min_rating = min(m['info']['rating'] for m in movies)
                best_movies = [m for m in movies if m['info']['rating'] == min_rating]
                label = "lowest"

            result = {
                "info": [{"title": m['title'], "year": m['year'], "actors": m['info']['actors'],
                        "directors": m['info']['directors'], "rating": m['info']['rating']} for m in best_movies]
            }
            
            print(f"Movies with the {label} rating:")
            pprint.pprint(result)
            return result

        except Exception as e:
            return f"Error retrieving movie stats: {e}"
        
    def delete_table(self, tableName):
        if tableName is None:
            tableName = "Movies"

        try:
            table_list = self.client.list_tables()['TableNames']
            if tableName in table_list:
                table = self.resource.Table(tableName)
                table.delete()
                return f"Table {tableName} successfully deleted."
            else:
                return f"Table {tableName} does not exist."
        except Exception as e:
            return f"Error deleting table: {e}"



    
    def check_valid_insert_movie_args(self, args):
        if args.title is None or args.year is None or args.directors is None or args.actors is None or args.release_date is None or args.rating is None:
            return False
        if not isinstance(args.year, int) or not len(str(args.year)) == 4:
            print("Year should be 4 digits")
            return False
        if not isinstance(args.directors, str) or not args.directors.strip():
            print("The list of directors must be seperated by commas")
            return False
        if not isinstance(args.actors, str) or not args.directors.strip():
            print("The list of actors must be seperated by commas")
            return False
 
        pattern = r"^\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4}$"
        if not re.fullmatch(pattern, args.release_date, re.IGNORECASE):
            print("The format must be DD MONTH YYYY")
            return False

        return True
    
    def dispatch(self, args):
        action = args.action
        response = ''
        if action == 'create_and_load_data':
            if args.table_name is None or args.file_name is None:
                response = 'Please provide the table name and file name'
            else:
                response = self.create_and_load_data(args.table_name, args.file_name)
        elif action == 'insert_movie':
            if not self.check_valid_insert_movie_args(args):
                response = ('Please provide the table name, title, year, directors, ' +
                    'actors, release_date, and rating\nExample usage: python ' +
                    'dynamodb_handler.py insert_movie --title "The Big New Movie" ' +
                    '--year 2015 --directors "Larry" --actors "Moe" ' +
                    '--release_date "23 Jan 2018" --rating 5.5')
            else:
                response = self.insert_movie(args.table_name, args.title, args.year, args.directors, args.actors, args.release_date, args.rating)
        elif action == 'delete_movie':
            if args.title is None:
                response = 'Please provide the title of the movie to delete.'
            else:
                response = self.delete_movie(args.table_name, args.title)
        elif action == 'update_movie':
            if not self.check_valid_insert_movie_args(args):
                response = ('Please provide the table name, title, year, directors, ' +
                            'actors, release_date, and rating for update.\nExample usage: python ' +
                            'dynamodb_handler.py update_movie --title "The Big New Movie" ' +
                            '--year 2015 --directors "Evan Goldberg, Seth Rogen" --actors "James Franco, Jonah Hill" ' +
                            '--release_date "23 Jan 2018" --rating 6.5')
            else:
                response = self.update_movie(args.table_name, args.year, args.title, args.directors, args.actors, args.release_date, args.rating)

        elif action == 'search_movie_actor':
            if args.actor is None:
                response = 'Please provide an actor name to search for.'
            else:
                response = self.search_movie_actor(args.table_name, args.actor)

        elif action == 'search_movie_actor_director':
            if args.actor is None or args.director is None:
                response = 'Please provide both actor and director names to search for.'
            else:
                response = self.search_movie_actor_director(args.table_name, args.actor, args.director)

        elif action == 'print_stats':
            if not args.highest_rating_movies and not args.lowest_rating_movies:
                response = 'Please specify either --highest_rating_movies or --lowest_rating_movies.'
            elif args.highest_rating_movies and args.lowest_rating_movies:
                response = 'You can only specify one option: --highest_rating_movies or --lowest_rating_movies.'
            else:
                response = self.print_stats(args.table_name, highest_rating=args.highest_rating_movies)

        elif action == 'delete_table':
            response = self.delete_table(args.table_name)
        return response


def main():
    parser = argparse.ArgumentParser(description='dynamic_handler')
    operations = ['create_and_load_data',  
               'insert_movie', 
               'delete_movie', 
               'update_movie', 
               'search_movie_actor', 
               'search_movie_actor_director', 
               'print_stats',
               'delete_table', 
               ]
    
    parser.add_argument('action', help="command", choices=operations)
    
    # no need to specify the table_name, always use the default table name
    parser.add_argument("--table_name", type=str, help="name of the table", default="Movies")
    parser.add_argument("--file_name", type=str, help="name of the file")
    
    parser.add_argument("-y", "--year", type=int, help="year of the movie")
    parser.add_argument("-t", "--title", type=str, help="title of the movie")
    # directors could be single director or multiple directors separated by comma
    # this directors is used in insert_movie and update_movie
    parser.add_argument("--directors", type=str, help="director(s) of the movie")
    # actors could be single actor or multiple actors separated by comma
    # this actors is used in insert_movie and update_movie
    parser.add_argument("--actors", type=str, help="actors(s) in the movie")
    parser.add_argument("--release_date", type=str, help="release date of the movie (23 Jan 2018)")
    parser.add_argument("--rating", type=float, help="rating of the movie")
    
    # this actor is used in search_movie_actor and search_movie_actor_director
    parser.add_argument("--actor", type=str, help="actor in the movie")
    # this director is used in search_movie_actor_director
    parser.add_argument("--director", type=str, help="director of the movie")
    
    # we assume the user does not set both highest_rating_movies and lowest_rating_movies
    # optional flag for highest_rating_movies
    parser.add_argument("--highest_rating_movies", action="store_true", help="flag to get highest rating movies")
    # optional flag for lowest_rating_movies
    parser.add_argument("--lowest_rating_movies", action="store_true", help="flag to get lowest rating movies")
    
    # optional flag for setting the region (no need to specify the region, always use us-west-2 as default region)
    parser.add_argument('--region', type=str, help='The region name', default='us-west-2')
    
    args = parser.parse_args()
    handler = DynamoDBHandler(args.region)
    response = handler.dispatch(args)
    print(response)
    
    # example usage
    # python dynamodb_handler.py create_and_load_data --file_name moviedata.json
    # python dynamodb_handler.py insert_movie --year 2015 --title "The Big New Movie" --directors "Evan Goldberg, Seth Rogen" --actors "James Franco, Jonah Hill" --release_date "23 Jan 2018" --rating 5.5
    # python dynamodb_handeer.py delete_movie --title "The Big New Movie"
    # python dynamodb_handler.py update_movie --year 2015 --title "The Big New Movie" --directors "Evan Goldberg, Seth Rogen" --actors "James Franco, Jonah Hill" --release_date "23 Jan 2018" --rating 6.5
    # python dynamodb_handler.py search_movie_actor --actor "Moe"
    # python dynamodb_handler.py search_movie_actor_director --actor "Moe" --director "Evan Goldberg"
    # python dynamodb_handler.py print_stats --highest_rating_movies
    # python dynamodb_handler.py print_stats --lowest_rating_movies
    # python dynamodb_handler.py delete_table

if __name__ == '__main__':
    main()

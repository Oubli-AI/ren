Rails.application.routes.draw do
  post '/api/token', to: 'token#create'
end


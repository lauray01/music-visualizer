# import pygame (might use it when I want it to look more videogame like)
import pyqtgraph as pg
import numpy as np

class AudioBar:
    
    def __init__(self, x, y, freq, color, width=50, min_height=10, max_height=100, min_decibel=-80, max_decibel=0):
        self.x = x
        self.y = y
        self.freq = freq
        self.color = color
        self.width = width
        self.min_height = min_height
        self.max_height = max_height
        self.min_decibel = min_decibel
        self.max_decibel = max_decibel
        self.__decibel_height_ratio = (self.max_height - self.min_height)/(self.max_decibel - self.min_decibel)
        
    def update(self, dt, decibel):
        desired_height = decibel * self.__decibel_height_ratio + self.max_height
        speed = (desired_height - self.height)/0.1
        self.height += speed * dt
        #self.height = clamp(self.min_height, self.max_height, self.height)
    #def render(self, screen):


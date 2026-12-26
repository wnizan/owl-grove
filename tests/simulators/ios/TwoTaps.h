#import <UIKit/UIKit.h>
@interface TwoTaps : NSObject
// two short touches, `gap` seconds apart. Not doubleTap(): the page gets only the first touch of that one, even on an empty page
+ (void)at:(CGPoint)p gap:(double)gap dx:(double)dx;
@end
